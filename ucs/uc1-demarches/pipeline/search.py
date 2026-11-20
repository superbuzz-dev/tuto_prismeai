"""Étape 7 du RAG (M13) : recherche avancée, un mode par technique pour mesurer le gain de chacune.

- rag/rag.yml         : base, k, seuils, modèles (hyde, rerank)
- rag/data_model.yml  : valeurs de thématique / territoire pour normaliser la question

Modes :
  simple   question → embedding → similarité cosinus (plateforme) → top k
  rewrite  le LLM reformule la question dans le vocabulaire administratif → recherche
  filtres  la question est classée avec le data model → filtre sur la thématique (côté client, sur les tags),
           bonus pour le territoire
  hyde     le LLM rédige une réponse hypothétique → on cherche avec elle
  multi    question + 2 reformulations + HyDE → 4 recherches fusionnées (RRF) + filtres
  rerank   multi sur k_large candidats → le LLM note chaque passage de 0 à 10 → top k (note ≥ seuil)
           aucun passage au-dessus du seuil → « pas d'information » (anti-hallucination)

Un seul appel LLM prépare la question (reformulations, HyDE, classification) ; un second pour le reranking.

    python ucs/uc1-demarches/pipeline/search.py "combien coûte la cantine ?" --mode rerank
    python ucs/uc1-demarches/pipeline/search.py "…" --mode multi --voisins   # + chunks précédent / suivant

Utilisable aussi depuis eval.py : from search import rechercher
"""
import argparse
import sys
import time
from functools import lru_cache

from prismeai._exceptions import RateLimitError

import commun
from commun import DM, appeler_llm, client, conf

R = conf["recherche"]
MODES = ["simple", "rewrite", "filtres", "hyde", "multi", "rerank"]
kb = client().knowledge_bases


@lru_cache
def base_id() -> str:
    kb_id = commun.base_id()
    if not kb_id:
        sys.exit("Base pas encore créée : lancer d'abord upload.py --envoyer")
    return kb_id


def liste(champ: str) -> str:
    return "\n".join(f"- [{k}] {(v or {}).get('label', k)}"
                     + (f" — {', '.join(v['synonymes'])}" if (v or {}).get("synonymes") else "")
                     for k, v in DM[champ]["valeurs"].items())


def enum(champ: str) -> dict:
    return {"type": "array", "items": {"type": "string", "enum": list(DM[champ]["valeurs"])}}


SCHEMA_PREPA = {
    "type": "object",
    "properties": {
        "reformulations": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 2},
        "hyde": {"type": "string"},
        "thematique": enum("thematique"),
        "territoire": enum("territoire"),
    },
    "required": ["reformulations", "hyde", "thematique", "territoire"],
}

PROMPT_PREPA = f"""Tu prépares la recherche d'un habitant dans la documentation de la Ville de Marseille.
- reformulations : 2 reformulations de la question dans le vocabulaire administratif (termes officiels, sans sigles familiers).
- hyde : en 3 phrases, dans le style d'une fiche démarche de la Ville de Marseille, le passage qui répondrait
  à la question. N'invente pas de chiffres précis.
- thematique : la ou les thématiques de la question (vide si tu n'es pas sûr), parmi :
{liste("thematique")}
- territoire : seulement si la question cite un arrondissement, un quartier ou un secteur (sinon vide), parmi :
{liste("territoire")}"""


@lru_cache(maxsize=256)
def preparer(question: str) -> dict:
    return appeler_llm("hyde", PROMPT_PREPA, question, SCHEMA_PREPA)


# ---------- Recherche plateforme, filtres, fusion ----------

def chercher(texte: str, k: int) -> list[dict]:
    params = {"query": texte, "limit": k}
    if R.get("min_score") is not None:
        params["min_score"] = R["min_score"]
    for attente in (2, 5, 15, 30, 60, None):  # « Too many requests » → pause croissante puis nouvel essai
        try:
            data = kb.search(base_id(), **params).get("data", [])
            break
        except RateLimitError:
            if attente is None:
                raise
            time.sleep(attente)
    return [{"chunk_id": r["tags"].get("chunk_id"), "score": r["score"], "tags": r["tags"],
             "texte": r["content"][0]["text"] if r.get("content") else ""} for r in data]


def valeurs_tag(r: dict, champ: str) -> set:
    return {v for k, v in r["tags"].items() if k == champ or k.startswith(champ + "_")}


def filtrer(resultats: list[dict], prepa: dict) -> list[dict]:
    """Filtre sûr : thématique (si aucun résultat ne reste, on garde tout). Territoire : bonus, pas exclusion."""
    if prepa["thematique"]:
        gardes = [r for r in resultats if valeurs_tag(r, "thematique") & set(prepa["thematique"])]
        resultats = gardes or resultats
    if prepa["territoire"]:
        cible = set(prepa["territoire"])
        resultats = sorted(resultats, key=lambda r: not (valeurs_tag(r, "territoire") & cible))  # tri stable
    return resultats


def rrf(listes: list[list[dict]]) -> list[dict]:
    """Reciprocal Rank Fusion : score = Σ 1 / (rrf_k + rang)."""
    score, par_id = {}, {}
    for liste_ in listes:
        for rang, r in enumerate(liste_, start=1):
            score[r["chunk_id"]] = score.get(r["chunk_id"], 0) + 1 / (R["rrf_k"] + rang)
            par_id.setdefault(r["chunk_id"], r)
    return [par_id[c] | {"rrf": round(s, 4)} for c, s in sorted(score.items(), key=lambda x: -x[1])]


# ---------- Reranking par LLM ----------

SCHEMA_RERANK = {
    "type": "object",
    "properties": {"notes": {"type": "array", "items": {
        "type": "object",
        # la raison AVANT la note : le LLM justifie puis note, et ne mélange plus les deux champs
        "properties": {"id": {"type": "integer"},
                       "raison": {"type": "string", "description": "10 mots maximum"},
                       "note": {"type": "integer", "minimum": 0, "maximum": 10, "description": "un entier de 0 à 10, rien d'autre"}},
        "required": ["id", "raison", "note"]}}},
    "required": ["notes"],
}

PROMPT_RERANK = """Pour chaque passage numéroté, le passage permet-il de répondre à la question ?
Donne d'abord une raison (10 mots maximum), puis une note ENTIÈRE de 0 (hors sujet) à 10 (répond exactement
et complètement). Sois exigeant : un passage du bon thème qui ne contient pas la réponse vaut au plus 4.
Note TOUS les passages, un objet par passage."""


def entier(v) -> int | None:
    """« 8 » ou 8 → 8 ; texte ou note hors 0–10 → None (réponse mal formée)."""
    try:
        n = int(float(v))
    except (TypeError, ValueError):
        return None
    return n if 0 <= n <= 10 else None


def reranker(question: str, candidats: list[dict], essais: int = 3) -> list[dict]:
    passages = "\n\n".join(f"[{i}]\n{c['texte']}" for i, c in enumerate(candidats))
    for _ in range(essais):
        notes = appeler_llm("rerank", PROMPT_RERANK, f"Question : {question}\n\n{passages}", SCHEMA_RERANK)["notes"]
        par_i = {}
        for n in notes:
            try:
                i = int(n.get("id"))
            except (TypeError, ValueError):
                continue
            note = entier(n.get("note"))
            if 0 <= i < len(candidats) and note is not None:
                par_i[i] = candidats[i] | {"note": note, "raison": n.get("raison", "")}
        if len(par_i) == len(candidats):  # chaque passage a une note lisible
            break
    # passage sans note lisible après les essais → écarté (prudence)
    return sorted([c for c in par_i.values() if c["note"] >= R["note_min_rerank"]], key=lambda c: -c["note"])


# ---------- Point d'entrée ----------

def rechercher(question: str, mode: str = "simple", k: int | None = None) -> list[dict]:
    k = k or R["k_final"]
    if mode == "simple":
        return chercher(question, k)
    prepa = preparer(question)
    if mode == "rewrite":
        return chercher(prepa["reformulations"][0], k)
    if mode == "filtres":
        return filtrer(chercher(question, R["k_large"]), prepa)[:k]
    if mode == "hyde":
        return chercher(prepa["hyde"], k)
    requetes = [question, *prepa["reformulations"], prepa["hyde"]]
    fusion = filtrer(rrf([chercher(q, R["k_large"]) for q in requetes]), prepa)
    if mode == "multi":
        return fusion[:k]
    if mode == "rerank":
        return reranker(question, fusion[:R["k_large"]])[:k]
    raise ValueError(f"mode inconnu : {mode} (attendu : {', '.join(MODES)})")


@lru_cache
def index_documents() -> dict:
    """chunk_id → id du document dans la base (pour retrouver les chunks voisins)."""
    return {(d.get("metadata") or {}).get("chunk_id"): d["id"] for d in kb.documents.list(base_id(), limit=100)}


def texte_du_chunk(chunk_id: str) -> str:
    doc = index_documents().get(chunk_id)
    return next(iter(kb.documents.chunks(base_id(), doc)), {}).get("text", "") if doc else ""


def corps(texte: str) -> str:
    """Le texte sans l'en-tête de contexte (4 premières lignes) ni les questions finales, pour l'affichage."""
    lignes = texte.split("\n")[5:]
    fin = next((i for i, l in enumerate(lignes) if l.startswith("Questions auxquelles")), len(lignes))
    return " ".join(" ".join(lignes[:fin]).split())


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("question")
    a.add_argument("--mode", choices=MODES, default="simple")
    a.add_argument("-k", type=int, help=f"nombre de résultats (défaut {R['k_final']})")
    a.add_argument("--voisins", action="store_true", help="afficher aussi les chunks précédent / suivant")
    a = a.parse_args()

    if a.mode != "simple":
        p = preparer(a.question)
        print(f"Thématique : {p['thematique'] or '—'}   Territoire : {p['territoire'] or '—'}")
        if a.mode in ("rewrite", "multi", "rerank"):
            print("Reformulations : " + " / ".join(p["reformulations"]))
        if a.mode in ("hyde", "multi", "rerank"):
            print(f"HyDE : {p['hyde']}")
        print()

    resultats = rechercher(a.question, a.mode, a.k)
    if not resultats:
        print("Pas d'information dans la base pour répondre à cette question.")
    for i, r in enumerate(resultats, start=1):
        mesure = f"note {r['note']}/10 ({r['raison']})" if "note" in r else (f"rrf {r['rrf']}" if "rrf" in r else f"score {r['score']:.3f}")
        print(f"{i}. {r['chunk_id']}   {mesure}")
        print(f"   {corps(r['texte'])[:220]}…")
        if a.voisins:
            for sens in ("prev_chunk_id", "next_chunk_id"):
                if r["tags"].get(sens):
                    print(f"   {'↑' if sens.startswith('prev') else '↓'} {r['tags'][sens]} : {corps(texte_du_chunk(r['tags'][sens]))[:120]}…")
