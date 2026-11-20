"""Étape 6 du RAG (M13) : contrôler ce que la plateforme a indexé.

Lecture seule. Compare la base Knowledges avec rag/build/out/ (texte embeddé) et son manifest.jsonl (tags, metadata) :
- chaque fichier local est dans la base, et rien d'inconnu n'y traîne ;
- statut « completed » ;
- 1 fichier → 1 chunk (sinon la taille de chunk de la base est trop petite) ;
- texte du chunk identique au fichier envoyé (pas de perte au parsing, accents corrects) ;
- tags et metadata présents avec les bonnes valeurs.

Sortie : OK, ou la liste des écarts. On ne passe pas à la recherche tant que ce n'est pas propre.

    python ucs/uc1-demarches/pipeline/check.py
"""
import json
import sys
import unicodedata

from commun import IDS_EN_TAGS, a_plat, base_id, chemin, client

OUT = chemin("out")
kb = client().knowledge_bases


def normaliser(texte: str) -> str:
    """On compare le fond : mêmes caractères (forme Unicode NFC), espaces et retours à la ligne ignorés."""
    return " ".join(unicodedata.normalize("NFC", texte).split())


def premier_ecart(a: str, b: str) -> str:
    i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return f"position {i} : attendu « {a[max(0, i - 30):i + 30]} » / indexé « {b[max(0, i - 30):i + 30]} »"


if not base_id():
    sys.exit("Base pas encore créée : lancer d'abord upload.py --envoyer")
base = kb.get(base_id())

manifest = {m["metadata"]["chunk_id"]: m for m in map(json.loads, (OUT / "manifest.jsonl").read_text().splitlines())}
docs = {(d.get("metadata") or {}).get("chunk_id"): d for d in kb.documents.list(base["id"], limit=100)}

ecarts = []
for cid in sorted(set(manifest) - set(docs)):
    ecarts.append((cid, "absent de la base"))
for cid in sorted(set(docs) - set(manifest)):
    ecarts.append((cid or "(sans chunk_id)", "dans la base mais pas dans build/out"))

for cid in sorted(set(manifest) & set(docs)):
    m, d = manifest[cid], docs[cid]

    if d["status"] != "completed":
        ecarts.append((cid, f"statut {d['status']} {d.get('last_error') or ''}".strip()))
        continue

    chunks = list(kb.documents.chunks(base["id"], d["id"]))
    if len(chunks) != 1:
        ecarts.append((cid, f"{len(chunks)} chunks au lieu de 1 (taille de chunk de la base trop petite ?)"))

    attendu = normaliser((OUT / m["fichier"]).read_text())
    indexe = normaliser(" ".join(c["text"] for c in sorted(chunks, key=lambda c: c["chunk_index"])))
    if attendu != indexe:
        ecarts.append((cid, "texte différent — " + premier_ecart(attendu, indexe)))

    tags_attendus = {k: a_plat(v) for k, v in m["tags"].items()} | {k: a_plat(m["metadata"][k]) for k in IDS_EN_TAGS}
    for k, v in tags_attendus.items():
        if d["tags"].get(k) != v:
            ecarts.append((cid, f"tag {k} : attendu « {v} », trouvé « {d['tags'].get(k)} »"))

    for k, v in m["metadata"].items():
        if d["metadata"].get(k) != a_plat(v):
            ecarts.append((cid, f"metadata {k} : attendu « {a_plat(v)[:60]} », trouvé « {str(d['metadata'].get(k))[:60]} »"))
    if not d["metadata"].get("embedded_at"):
        ecarts.append((cid, "metadata embedded_at absente"))

print(f"Base « {base['name']} » ({base['id']}) : {len(docs)} documents, {len(manifest)} fichiers locaux")
if not ecarts:
    print("OK — tout ce qui est indexé correspond à build/out/")
else:
    print(f"{len(ecarts)} écart(s) :")
    for cid, msg in ecarts:
        print(f"  ✗ {cid} : {msg}")
    sys.exit(1)
