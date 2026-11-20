"""Étape 4 du RAG (M13) : composer le texte embeddé et préparer l'envoi.

- rag/build/chunks_enrichis.jsonl : entrée (sortie de enrich.py)
- rag/data_model.yml              : libellés des valeurs (le texte embeddé contient le libellé, les tags la clé)
- rag/rag.yml                     : dossier de sortie, taille de chunk de la base (1 fichier = 1 chunk)
- rag/build/out/<chunk_id>.md     : le texte qui sera embeddé, un fichier par chunk
- rag/build/out/manifest.jsonl    : pour chaque fichier, les tags (filtrables) et la metadata (ids, chaînage…)

Texte embeddé = en-tête de contexte + chunk + 4 questions + mots-clés + URL d'origine (citée par l'agent).
Contrôle : chaque fichier doit tenir sous la taille de chunk de la base, sinon la plateforme le recouperait.

    python ucs/uc1-demarches/pipeline/build.py
"""
import json
import sys
from datetime import date

import tiktoken

from commun import DM, TYPES, chemin, conf, rel

ENTREE = chemin("enrichis")
OUT = chemin("out")
TAILLE_BASE = conf["base"]["taille_chunk"]
ENC = tiktoken.get_encoding(conf["chunk"]["tokenizer"])

TAGS = ["doc_type", "direction", "audience", "confidentialite", "donnees_personnelles", "statut",
        "indexation", "thematique", "public_cible", "territoire"]
METADATA = ["chunk_id", "doc_id", "position", "prev_chunk_id", "next_chunk_id", "section_path",
            "doc_title", "doc_version", "date_effet", "source_uri", "summary", "keywords", "questions"]


def label(champ: str, cle: str) -> str:
    if champ == "doc_type":
        return TYPES.get(cle, {}).get("label", cle)
    return (DM[champ]["valeurs"].get(cle) or {}).get("label", cle)


def date_fr(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def texte_embedde(c: dict) -> str:
    section = c["section_path"].split(" > ", 1)[1] if " > " in c["section_path"] else c["section_path"]
    lignes = [
        f"Document : {c['doc_title']} ({label('doc_type', c['doc_type'])}, version {c['doc_version']}, "
        f"en vigueur depuis le {date_fr(c['date_effet'])})",
        f"Section : {section}",
        f"Thématique : {', '.join(label('thematique', t) for t in c['thematique'])}",
        f"Public : {', '.join(label('public_cible', p) for p in c['public_cible'])}",
        "",
        c["texte"],
        "",
        "Questions auxquelles ce passage répond :",
        *[f"- {q}" for q in c["questions"]],
        f"Mots clés : {', '.join(c['keywords'])}",
        f"Source : {c['source_uri']}",
    ]
    return "\n".join(lignes) + "\n"


def tags(c: dict) -> dict:
    """Tags = clés canoniques, une valeur par clé : champ multiple → thematique, thematique_2, thematique_3."""
    resultat = {}
    for champ in TAGS:
        valeurs = c[champ] if isinstance(c[champ], list) else [c[champ]]
        for i, v in enumerate(valeurs):
            resultat[champ if i == 0 else f"{champ}_{i + 1}"] = v
    return resultat


if not ENTREE.exists():
    sys.exit(f"{ENTREE} introuvable : lancer d'abord enrich.py")
chunks = [json.loads(l) for l in ENTREE.read_text().splitlines()]

# on repart d'un dossier propre : un chunk supprimé ne doit pas laisser de fichier orphelin
OUT.mkdir(parents=True, exist_ok=True)
for ancien in OUT.glob("*.md"):
    ancien.unlink()

manifest, trop_longs, exclus = [], [], 0
for c in chunks:
    if c["indexation"] == "exclu":
        exclus += 1
        continue
    texte = texte_embedde(c)
    n = len(ENC.encode(texte))
    if n > TAILLE_BASE:
        trop_longs.append((c["chunk_id"], n))
    fichier = OUT / f"{c['chunk_id']}.md"
    fichier.write_text(texte)
    manifest.append({"fichier": fichier.name, "tokens": n, "tags": tags(c),
                     "metadata": {k: c[k] for k in METADATA}})

(OUT / "manifest.jsonl").write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in manifest))

t = [m["tokens"] for m in manifest]
print(f"{len(manifest)} fichiers → {rel(OUT)}/   (+ manifest.jsonl)   exclus : {exclus}")
print(f"tokens du texte embeddé : min {min(t)} / max {max(t)}   — taille de chunk de la base : {TAILLE_BASE}")
if trop_longs:
    print(f"⚠ {len(trop_longs)} fichier(s) dépassent {TAILLE_BASE} tokens : la plateforme les recouperait")
    for cid, n in trop_longs:
        print(f"  {cid} : {n} tokens")
else:
    print("✓ tous les fichiers tiennent dans un seul chunk de la base")
if len(manifest) > 200:
    print(f"⚠ {len(manifest)} fichiers > 200 : limite de documents par base (voir tuto § 5, options A / B / C)")
