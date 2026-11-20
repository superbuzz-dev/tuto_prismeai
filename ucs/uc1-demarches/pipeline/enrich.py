"""Étape 3 du RAG (M13) : enrichir les chunks, guidé par le data model.

- rag/data_model.yml              : valeurs autorisées (clés, libellés, synonymes) → schéma JSON avec enum
- rag/rag.yml                     : modèle LLM (clé de config/<env>.yml), fichiers, parallélisme
- rag/build/chunks.jsonl          : entrée (sortie de chunk.py)
- rag/build/chunks_enrichis.jsonl : sortie, un chunk enrichi par ligne
- rag/build/revue.jsonl           : valeurs « autre » ou anomalies à relire (on enrichit alors les synonymes)

Deux passes, via le LLM Gateway de Prisme.ai :
1. document : direction, audience, confidentialite, donnees_personnelles, statut (hérités par tous les chunks)
2. chunk    : summary, keywords, 4 questions, thematique, public_cible, territoire

Sortie structurée : le LLM Gateway ignore `response_format: json_schema` pour Claude,
on force donc un appel d'outil (`tools` + `tool_choice`) dont les paramètres sont le schéma.

Un chunk déjà enrichi avec le même texte n'est pas renvoyé au LLM (relance sans surcoût).

    python ucs/uc1-demarches/pipeline/enrich.py
"""
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from commun import DM, TYPES, appeler_llm, chemin, conf, rel

ENTREE = chemin("chunks")
SORTIE = chemin("enrichis")
REVUE = chemin("revue")
PARALLELES = conf["llm"]["appels_paralleles"]
EXTRAIT = conf["llm"]["extrait_document_car"]

CHAMPS_DOC = ["direction", "audience", "confidentialite", "donnees_personnelles", "statut"]
CHAMPS_CHUNK = ["thematique", "public_cible", "territoire"]
DURCISSABLES = ["confidentialite", "donnees_personnelles"]  # le LLM peut monter le niveau, jamais le baisser


# ---------- Le data model devient un schéma JSON + un texte pour le prompt ----------

def valeurs(champ: str) -> list[str]:
    return list(DM[champ]["valeurs"].keys())


def enum_de(champ: str) -> dict:
    return {"type": "string", "enum": valeurs(champ)}


def liste_pour_prompt(champ: str) -> str:
    """- [titres_identite] Carte d'identité et passeport — synonymes : CNI, passeport…"""
    lignes = [f"{champ} :"]
    for cle, v in DM[champ]["valeurs"].items():
        v = v or {}
        syn = f" — synonymes : {', '.join(v['synonymes'])}" if v.get("synonymes") else ""
        lignes.append(f"- [{cle}] {v.get('label', cle)}{syn}")
    return "\n".join(lignes)


SUGGESTION = {"type": "string", "description": "Si tu as choisi « autre » quelque part : la valeur que tu aurais proposée. Sinon vide."}

SCHEMA_DOC = {
    "type": "object",
    "properties": {c: enum_de(c) for c in CHAMPS_DOC} | {"suggestion_autre": SUGGESTION},
    "required": CHAMPS_DOC,
}

SCHEMA_CHUNK = {
    "type": "object",
    "properties": {
        "summary": {"type": "string", "description": "1 à 2 phrases, 300 caractères max"},
        "keywords": {"type": "array", "items": {"type": "string"}, "maxItems": 5},
        "questions": {"type": "array", "items": {"type": "string"}, "minItems": 4, "maxItems": 4},
        "thematique": {"type": "array", "items": enum_de("thematique"), "minItems": 1, "maxItems": 3},
        "public_cible": {"type": "array", "items": enum_de("public_cible"), "minItems": 1},
        "territoire": {"type": "array", "items": enum_de("territoire"), "minItems": 1},
        "suggestion_autre": SUGGESTION,
    },
    "required": ["summary", "keywords", "questions", "thematique", "public_cible", "territoire"],
}

CONSIGNES = """Tu classes des documents de la Ville de Marseille pour un moteur de recherche (RAG).
Pour chaque champ contrôlé, choisis UNIQUEMENT parmi les valeurs proposées (clé entre crochets).
Les synonymes t'aident à reconnaître la bonne valeur ; ne les recopie jamais.
Si aucune valeur ne convient, choisis "autre" (quand elle existe) et indique ta proposition dans suggestion_autre."""

PROMPT_DOC = CONSIGNES + "\n\n" + "\n\n".join(liste_pour_prompt(c) for c in CHAMPS_DOC)

PROMPT_CHUNK = CONSIGNES + "\n\n" + "\n\n".join(liste_pour_prompt(c) for c in CHAMPS_CHUNK) + """

summary : 1 à 2 phrases factuelles qui disent ce que l'extrait permet de savoir.
keywords : 5 mots-clés maximum, termes qu'un habitant taperait (sigles compris).
questions : 4 questions qu'un habitant poserait et auxquelles CET extrait répond,
formulées avec ses mots (familiers, sigles, fautes courantes), pas avec ceux du document.
territoire : ville_entiere sauf si l'extrait ne concerne qu'un ou plusieurs secteurs."""


# ---------- Règles appliquées par le code, après le LLM ----------

def controler(champ: str, valeur, chunk_id: str, revue: list) -> list | str:
    """Valeur hors liste → « autre » (ou retirée si le champ n'a pas d'« autre ») ; « autre » → revue."""
    autorisees = valeurs(champ)
    liste = valeur if isinstance(valeur, list) else [valeur]
    propres = []
    for v in liste:
        if v not in autorisees:
            revue.append({"chunk_id": chunk_id, "champ": champ, "probleme": "hors data model", "valeur": v})
            v = "autre" if "autre" in autorisees else None
        if v == "autre":
            revue.append({"chunk_id": chunk_id, "champ": champ, "probleme": "autre", "valeur": v})
        if v and v not in propres:
            propres.append(v)
    return propres if isinstance(valeur, list) else (propres[0] if propres else None)


def appliquer_defauts(doc_type: str, champs: dict) -> dict:
    """Les défauts du doc_type s'imposent ; confidentialite / donnees_personnelles : on garde le plus strict."""
    defaut = TYPES[doc_type].get("defaut", {})
    for champ, v in defaut.items():
        if champ in DURCISSABLES and champs.get(champ) in valeurs(champ):
            ordre = valeurs(champ)
            champs[champ] = max(v, champs[champ], key=ordre.index)
        else:
            champs[champ] = v
    if "indexation" not in champs:
        champs["indexation"] = "rag"
    if champs.get("donnees_personnelles") in ("sensibles", "mineurs", "judiciaires") and champs["indexation"] == "rag":
        champs["indexation"] = "rag_restreint"
    return champs


# ---------- Passes document et chunk ----------

CHAMPS_LLM = ["summary", "keywords", "questions"] + CHAMPS_CHUNK


def reprise(c: dict, deja: dict) -> dict:
    """Chunk déjà enrichi : champs structurels relus (source_uri, chaînage…), champs LLM réutilisés."""
    return c | {k: deja[c["chunk_id"]][k] for k in CHAMPS_LLM + CHAMPS_DOC + ["indexation"]}


def enrichir_document(chunks: list[dict], deja: dict) -> tuple[list[dict], list[dict]]:
    revue, premier = [], chunks[0]

    # passe 1 : document (réutilisée si tous les chunks sont déjà enrichis à l'identique)
    if all(c["chunk_id"] in deja and deja[c["chunk_id"]]["texte"] == c["texte"] for c in chunks):
        return [reprise(c, deja) for c in chunks], []

    extrait = "\n\n".join(c["texte"] for c in chunks)[:EXTRAIT]
    label_type = TYPES[premier["doc_type"]].get("label", premier["doc_type"])
    rep = appeler_llm("enrichissement", PROMPT_DOC, f"Titre : {premier['doc_title']}\nType : {label_type}\n\n{extrait}", SCHEMA_DOC)
    champs_doc = {c: controler(c, rep.get(c), premier["doc_id"], revue) for c in CHAMPS_DOC}
    if rep.get("suggestion_autre"):
        revue.append({"chunk_id": premier["doc_id"], "champ": "document", "probleme": "suggestion", "valeur": rep["suggestion_autre"]})
    champs_doc = appliquer_defauts(premier["doc_type"], champs_doc)
    if champs_doc["indexation"] == "exclu":
        return [], revue  # ne doit pas arriver : convert.py exclut déjà ces documents

    # passe 2 : chunks, dans l'ordre (le résumé du précédent sert de contexte)
    resultat, resume_prec = [], None
    for c in chunks:
        if c["chunk_id"] in deja and deja[c["chunk_id"]]["texte"] == c["texte"]:
            e = reprise(c, deja) | champs_doc
        else:
            contexte = (f"Document : {c['doc_title']}\nSection : {c['section_path']}\n"
                        f"Résumé de l'extrait précédent : {resume_prec or '(début du document)'}\n\nExtrait :\n{c['texte']}")
            rep = appeler_llm("enrichissement", PROMPT_CHUNK, contexte, SCHEMA_CHUNK)
            e = c | champs_doc | {
                "summary": rep.get("summary", "")[:300],
                "keywords": rep.get("keywords", [])[:5],
                "questions": rep.get("questions", [])[:4],
            }
            for champ in CHAMPS_CHUNK:
                e[champ] = controler(champ, rep.get(champ, []), c["chunk_id"], revue)
            if len(e["questions"]) != 4:
                revue.append({"chunk_id": c["chunk_id"], "champ": "questions", "probleme": f"{len(e['questions'])} questions au lieu de 4"})
            if rep.get("suggestion_autre"):
                revue.append({"chunk_id": c["chunk_id"], "champ": "chunk", "probleme": "suggestion", "valeur": rep["suggestion_autre"]})
        resume_prec = e["summary"]
        resultat.append(e)
    return resultat, revue


# ---------- Programme ----------

if not ENTREE.exists():
    sys.exit(f"{ENTREE} introuvable : lancer d'abord chunk.py")
chunks = [json.loads(l) for l in ENTREE.read_text().splitlines()]
deja = {}
if SORTIE.exists():
    deja = {e["chunk_id"]: e for e in map(json.loads, SORTIE.read_text().splitlines())}

par_doc = defaultdict(list)
for c in chunks:
    par_doc[c["doc_id"]].append(c)

with ThreadPoolExecutor(PARALLELES) as pool:
    resultats = list(pool.map(lambda cs: enrichir_document(cs, deja), par_doc.values()))

enrichis = [e for r, _ in resultats for e in r]
revue = [x for _, r in resultats for x in r]
SORTIE.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in enrichis))
REVUE.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in revue))

# ---------- Statistiques ----------
print(f"{len(enrichis)} chunks enrichis → {rel(SORTIE)}   ({len(revue)} lignes à revoir → {rel(REVUE)})")
for champ in CHAMPS_DOC + CHAMPS_CHUNK + ["indexation"]:
    compte = Counter(v for e in enrichis for v in (e[champ] if isinstance(e[champ], list) else [e[champ]]))
    print(f"  {champ:22} " + ", ".join(f"{k} {n}" for k, n in compte.most_common()))
autres = sum(1 for e in enrichis if any("autre" in (e[c] if isinstance(e[c], list) else [e[c]]) for c in CHAMPS_DOC + CHAMPS_CHUNK))
print(f"taux d'« autre » : {autres}/{len(enrichis)} chunks ({100 * autres / max(len(enrichis), 1):.0f} %) — objectif < 5 %")
