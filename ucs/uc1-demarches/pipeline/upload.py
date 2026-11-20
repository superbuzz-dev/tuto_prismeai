"""Étape 5 du RAG (M13) : envoyer les chunks dans une base Knowledges de Prisme.ai.

- rag/rag.yml                  : nom, description et réglages de la base (découpage fixe > taille de nos chunks)
- rag/build/out/*.md           : un fichier par chunk (sortie de build.py)
- rag/build/out/manifest.jsonl : tags et metadata de chaque fichier

Par défaut : SIMULATION, rien n'est écrit. Ajouter --envoyer pour écrire sur la plateforme.

1. la base est retrouvée par son id, enregistré dans la config du workspace
   (config.value.knowledgeBases.uc1-demarches) ; absente → créée, et son id enregistré aussitôt.
   Jamais de recherche par nom : une base homonyme (ancien tuto, console) n'est pas touchée ;
2. pour chaque fichier : dépôt dans Storage (files.upload) puis rattachement à la base avec tags et metadata ;
3. idempotent : un chunk déjà présent avec le même contenu est ignoré ; un chunk modifié est signalé
   et remplacé seulement avec --remplacer ; un chunk présent dans la base mais plus dans build/out est
   signalé, JAMAIS supprimé (la suppression reste une décision humaine) ;
4. attend la fin de l'indexation.

Les tags reviennent avec chaque résultat de recherche : on y met aussi chunk_id, prev / next, doc_id,
version et date d'effet (filtrage côté client et élargissement aux chunks voisins).

    python ucs/uc1-demarches/pipeline/upload.py                         # simulation
    python ucs/uc1-demarches/pipeline/upload.py --envoyer --limite 1    # premier essai sur 1 fichier
    python ucs/uc1-demarches/pipeline/upload.py --envoyer               # tout
"""
import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone

from prismeai._exceptions import NotFoundError

from commun import IDS_EN_TAGS, a_plat, avec_patience, base_id, chemin, client, conf, enregistrer_base

BASE = conf["base"]
OUT = chemin("out")
PAUSE = BASE.get("pause_envoi_s", 1)

args = argparse.ArgumentParser()
args.add_argument("--envoyer", action="store_true", help="écrire sur la plateforme (sinon simulation)")
args.add_argument("--remplacer", action="store_true", help="remplacer les chunks dont le contenu a changé")
args.add_argument("--limite", type=int, help="n'envoyer que les N premiers fichiers (essai)")
args = args.parse_args()

if not (OUT / "manifest.jsonl").exists():
    sys.exit(f"{OUT / 'manifest.jsonl'} introuvable : lancer d'abord build.py")
kb = client().knowledge_bases
print("== " + ("ENVOI" if args.envoyer else "SIMULATION (ajouter --envoyer pour écrire)"))


# ---------- 1. La base ----------

REGLAGES = {
    "name": BASE["nom"],
    "description": BASE["description"],
    "parser": BASE["parseur"],
    "embedding": {"model": BASE["embedding"]},
    "chunking_strategy": {"type": BASE["decoupage"], "chunk_size": BASE["taille_chunk"],
                          "chunk_overlap": BASE["chevauchement"]},
}

base = None
kb_id = base_id()
if kb_id:
    try:
        base = kb.get(kb_id)
        print(f"Base « {base['name']} » : {kb_id}")
    except NotFoundError:
        print(f"Base {kb_id} enregistrée mais introuvable (supprimée ?) : elle sera recréée")
if base is None:
    print(f"Base « {BASE['nom']} » à créer : {json.dumps(REGLAGES['chunking_strategy'])}, "
          f"parser {BASE['parseur']}, {BASE['embedding']}")
    if args.envoyer:
        base = kb.create(**REGLAGES)
        enregistrer_base(base["id"])          # id enregistré AVANT l'envoi : une erreur ne crée pas de doublon
        print(f"  créée et enregistrée : {base['id']}")

# un paramètre mal nommé est ignoré sans erreur : on relit la base pour vérifier
if base:
    lu = kb.get(base["id"])
    strategie = lu.get("chunking_strategy") or {}
    ecarts = {k: strategie.get(k) for k, v in REGLAGES["chunking_strategy"].items() if strategie.get(k) != v}
    if lu.get("parser") != BASE["parseur"]:
        ecarts["parser"] = lu.get("parser")
    if (lu.get("embedding") or {}).get("model") != BASE["embedding"]:
        ecarts["embedding"] = lu.get("embedding")
    if ecarts:
        sys.exit(f"⚠ La base n'a pas les réglages attendus : {ecarts}\n"
                 "  Le découpage de la plateforme risque de recouper nos chunks : corriger avant d'envoyer.")
    print("✓ réglages de la base conformes à rag.yml")


# ---------- 2. Ce qui est déjà dans la base ----------

presents = {}
if base:
    for d in kb.documents.list(base["id"], limit=100):
        cid = (d.get("metadata") or {}).get("chunk_id")
        if cid:
            presents[cid] = d

manifest = [json.loads(ligne) for ligne in (OUT / "manifest.jsonl").read_text().splitlines()]
if args.limite:
    manifest = manifest[:args.limite]


def empreinte(m: dict) -> str:
    """Change si le texte embeddé, les tags ou la metadata changent."""
    contenu = (OUT / m["fichier"]).read_text() + json.dumps([m["tags"], m["metadata"]], sort_keys=True,
                                                             ensure_ascii=False)
    return hashlib.sha256(contenu.encode()).hexdigest()[:16]


# ---------- 3. Envoi ----------

compte = {"ajouté": 0, "inchangé": 0, "modifié": 0, "remplacé": 0}
for m in manifest:
    cid = m["metadata"]["chunk_id"]
    h = empreinte(m)
    existant = presents.get(cid)
    if existant and existant["metadata"].get("empreinte") == h:
        compte["inchangé"] += 1
        continue
    if existant and not args.remplacer:
        compte["modifié"] += 1
        print(f"  ≠ {cid} : contenu modifié (relancer avec --remplacer)")
        continue

    tags = {k: a_plat(v) for k, v in m["tags"].items()} | {k: a_plat(m["metadata"][k]) for k in IDS_EN_TAGS}
    metadata = {k: a_plat(v) for k, v in m["metadata"].items()} | {
        "empreinte": h, "embedded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}

    if not args.envoyer:
        compte["remplacé" if existant else "ajouté"] += 1
        continue
    if existant:
        kb.documents.delete(base["id"], existant["id"])  # remplacement d'un chunk généré, demandé par --remplacer
    fichier = avec_patience(client().files.upload, OUT / m["fichier"], filename=m["fichier"],
                            content_type="text/markdown")
    avec_patience(kb.documents.add, base["id"], native_file_id=fichier["id"], tags=tags, metadata=metadata)
    time.sleep(PAUSE)
    compte["remplacé" if existant else "ajouté"] += 1
    print(f"  + {cid}")

orphelins = sorted(set(presents) - {m["metadata"]["chunk_id"] for m in manifest}) if not args.limite else []
print(f"\n{len(manifest)} fichiers : " + ", ".join(f"{k} {n}" for k, n in compte.items()))
for cid in orphelins:
    print(f"  ? {cid} : dans la base mais plus dans build/out — non supprimé (décision humaine)")


# ---------- 4. Attendre l'indexation ----------

if args.envoyer and base and (compte["ajouté"] or compte["remplacé"]):
    print("Indexation…", end="", flush=True)
    for _ in range(60):
        n = kb.get(base["id"])["document_counts"]
        if n["queued"] + n["in_progress"] == 0:
            break
        print(".", end="", flush=True)
        time.sleep(5)
    print(f"\n{n['completed']} prêts, {n['failed']} en échec, {n['queued'] + n['in_progress']} en cours "
          f"— base {base['id']}")
