"""Étape 2 du RAG (M13) : découpage sémantique des documents Markdown.

- rag/rag.yml             : tailles min / cible / max en tokens, tokenizer, dossiers
- rag/build/md/*.md       : documents convertis par convert.py (en-tête YAML + Markdown)
- rag/build/chunks.jsonl  : un chunk par ligne (texte, section, position, chunk précédent / suivant)

Algorithme :
1. couper le document en sections selon les titres (#, ##, ###…) en gardant le chemin « Titre > Sous-titre » ;
2. section > max → répartie en morceaux de taille proche de la cible, aux paragraphes puis aux phrases ;
3. chunk < min → fusionné avec le suivant (ou le précédent) s'ils ont le même parent ;
4. tableaux, listes et blocs de code ne sont jamais coupés (signalés s'ils dépassent le max) ;
5. identifiants stables <doc_id>-<position:03d>, chaînage prev / next (null au début et à la fin).

    python ucs/uc1-demarches/pipeline/chunk.py
"""
import json
import math
import re
import statistics
import sys
from pathlib import Path

import tiktoken
import yaml

from commun import chemin, conf, rel

MD = chemin("md")
SORTIE = chemin("chunks")
MIN = conf["chunk"]["min_tokens"]
CIBLE_MIN, CIBLE_MAX = conf["chunk"]["cible_tokens"]
MAX = conf["chunk"]["max_tokens"]
ENC = tiktoken.get_encoding(conf["chunk"]["tokenizer"])

TITRE = re.compile(r"^(#{1,6})\s+(.+)$")
PHRASE = re.compile(r"(?<=[.!?…])\s+(?=[A-ZÀ-Ý«\"(•\-])")


def tokens(texte: str) -> int:
    return len(ENC.encode(texte))


# ---------- 1. Lecture : en-tête YAML, puis blocs ----------

def lire(fichier: Path) -> tuple[dict, str]:
    _, entete, corps = fichier.read_text().split("---\n", 2)
    return yaml.safe_load(entete), corps


def type_bloc(bloc: str) -> str:
    premiere = bloc.lstrip().splitlines()[0]
    if premiere.startswith("|"):
        return "tableau"
    if premiere.startswith("```"):
        return "code"
    if re.match(r"^\s*([-*•]|\d+[.)])\s", premiere):
        return "liste"
    return "texte"


def blocs(lignes: list[str]) -> list[dict]:
    """Paragraphes séparés par une ligne vide ; listes consécutives et blocs de code regroupés."""
    resultat, courant, dans_code = [], [], False
    for l in lignes + [""]:
        if l.startswith("```"):
            dans_code = not dans_code
        if l.strip() or dans_code:
            courant.append(l)
            continue
        if courant:
            texte = "\n".join(courant)
            t = type_bloc(texte)
            if resultat and t == "liste" and resultat[-1]["type"] == "liste":
                resultat[-1]["texte"] += "\n" + texte          # une liste reste entière
            else:
                resultat.append({"type": t, "texte": texte})
            courant = []
    return resultat


def sections(corps: str) -> list[dict]:
    """Une section = un titre + son contenu jusqu'au titre suivant. path = chemin des titres."""
    pile, resultat, lignes = [], [], []

    def fermer():
        if lignes and any(l.strip() for l in lignes):
            resultat.append({"path": [t for _, t in pile], "blocs": blocs(lignes)})

    for l in corps.splitlines():
        m = TITRE.match(l)
        if m:
            fermer()
            niveau = len(m.group(1))
            pile = [(n, t) for n, t in pile if n < niveau] + [(niveau, m.group(2).strip())]
            lignes = [l, ""]           # le titre reste dans le texte du chunk
        else:
            lignes.append(l)
    fermer()
    return resultat


# ---------- 2. Sections trop longues → morceaux ----------

def morceaux_de_phrases(texte: str) -> list[str]:
    """Un paragraphe trop long est coupé aux phrases."""
    return [p for p in PHRASE.split(texte) if p.strip()]


def repartir(section: dict) -> list[dict]:
    texte = "\n\n".join(b["texte"] for b in section["blocs"])
    n = tokens(texte)
    if n <= MAX:
        return [{"path": section["path"], "texte": texte, "depasse": False}]

    # unités insécables : blocs, ou phrases d'un paragraphe trop long
    unites = []
    for b in section["blocs"]:
        if b["type"] == "texte" and tokens(b["texte"]) > CIBLE_MAX:
            unites += [{"texte": p, "colle": True} for p in morceaux_de_phrases(b["texte"])]
        else:
            unites.append({"texte": b["texte"], "colle": False, "type": b["type"]})

    # taille visée : équilibrée pour éviter un dernier morceau minuscule
    vise = n / math.ceil(n / CIBLE_MAX)
    resultat, courant = [], []
    for u in unites:
        if courant and tokens(joindre(courant + [u])) > vise and tokens(joindre(courant)) >= CIBLE_MIN:
            resultat.append(courant)
            courant = []
        courant.append(u)
    if courant:
        resultat.append(courant)

    return [{"path": section["path"], "texte": joindre(m),
             "depasse": tokens(joindre(m)) > MAX} for m in resultat]


def joindre(unites: list[dict]) -> str:
    """Les phrases d'un même paragraphe sont jointes par un espace, les blocs par une ligne vide."""
    texte = ""
    for u in unites:
        sep = " " if (texte and u.get("colle") and not texte.endswith("\n")) else "\n\n"
        texte = u["texte"] if not texte else texte + sep + u["texte"]
    return texte


# ---------- 3. Chunks trop courts → fusion ----------

def meme_parent(a: dict, b: dict) -> bool:
    """b est dans le même sous-arbre que le parent de a : on ne traverse jamais un titre de niveau supérieur."""
    parent = a["path"][:-1]
    return b["path"][:len(parent)] == parent


def fusion(a: dict, b: dict) -> dict:
    # chemin : celui du parent si b est un sous-titre de a, sinon celui de la partie la plus longue
    if b["path"][:len(a["path"])] == a["path"]:
        path = a["path"]
    else:
        path = a["path"] if tokens(a["texte"]) >= tokens(b["texte"]) else b["path"]
    texte = a["texte"] + "\n\n" + b["texte"]
    return {"path": path, "texte": texte, "depasse": a["depasse"] or b["depasse"]}


def fusionner(chunks: list[dict]) -> list[dict]:
    # vers l'avant : un petit chunk absorbe le suivant
    resultat = []
    for c in chunks:
        p = resultat[-1] if resultat else None
        if p and tokens(p["texte"]) < MIN and meme_parent(p, c) and tokens(p["texte"] + c["texte"]) <= MAX:
            resultat[-1] = fusion(p, c)
        else:
            resultat.append(c)
    # vers l'arrière : un petit chunk restant rejoint le précédent
    final = []
    for c in resultat:
        p = final[-1] if final else None
        if p and tokens(c["texte"]) < MIN and meme_parent(c, p) and tokens(p["texte"] + c["texte"]) <= MAX:
            final[-1] = fusion(p, c)
        else:
            final.append(c)
    return final


# ---------- 4. Identifiants et chaînage ----------

def decouper(fichier: Path) -> list[dict]:
    doc, corps = lire(fichier)
    chunks = fusionner([m for s in sections(corps) for m in repartir(s)])
    ids = [f"{doc['doc_id']}-{i:03d}" for i in range(len(chunks))]
    return [{
        "chunk_id": ids[i],
        "doc_id": doc["doc_id"],
        "position": i,
        "prev_chunk_id": ids[i - 1] if i > 0 else None,
        "next_chunk_id": ids[i + 1] if i + 1 < len(ids) else None,
        "section_path": " > ".join(c["path"]),
        "tokens": tokens(c["texte"]),
        "depasse_max": c["depasse"],
        **{k: doc[k] for k in ("doc_title", "doc_type", "doc_version", "date_effet", "source_uri", "source_fichier")},
        "texte": c["texte"],
    } for i, c in enumerate(chunks)]


# ---------- 5. Sortie et statistiques ----------

fichiers = sorted(MD.glob("*.md"))
if not fichiers:
    sys.exit(f"Aucun document dans {MD} : lancer d'abord convert.py")

tous = []
print(f"{'document':62} {'chunks':>6} {'min':>5} {'méd.':>5} {'max':>5}")
for f in fichiers:
    chunks = decouper(f)
    tous += chunks
    t = [c["tokens"] for c in chunks]
    print(f"{f.stem[:62]:62} {len(t):6} {min(t):5} {int(statistics.median(t)):5} {max(t):5}")

SORTIE.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in tous))

t = [c["tokens"] for c in tous]
dans_cible = sum(CIBLE_MIN <= x <= CIBLE_MAX for x in t)
print(f"\n{len(tous)} chunks → {rel(SORTIE)}")
print(f"tokens : min {min(t)} / médiane {int(statistics.median(t))} / max {max(t)}")
print(f"dans la cible {CIBLE_MIN}–{CIBLE_MAX} : {dans_cible}/{len(t)} ({100 * dans_cible / len(t):.0f} %)  — objectif > 90 %")
print(f"sous le min {MIN} : {sum(x < MIN for x in t)}   au-dessus du max {MAX} : {sum(x > MAX for x in t)}")
for c in tous:
    if c["depasse_max"]:
        print(f"  ⚠ {c['chunk_id']} : {c['tokens']} tokens (tableau / liste insécable)")
