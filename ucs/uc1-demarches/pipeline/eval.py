"""Étape 8 du RAG (M13) : évaluer chaque mode de recherche sur un jeu de questions.

- rag/eval/questions.jsonl : {"question", "attendu": [chunk_id…] (vide = hors corpus), "categorie"}
                             écrit à la main — PAS avec les questions générées à l'étape 3 (déjà dans l'index)
- rag/build/eval_resultats.jsonl : détail par question et par mode (rang trouvé, chunks renvoyés, durée)

Mesures, par mode :
  Rappel@k      le bon chunk (un des attendus) est dans les k premiers          cible ≥ 95 %
  MRR           moyenne de 1 / rang du premier bon chunk (0 si absent)          cible ≥ 0,8
  Refus correct hors corpus : aucun résultat renvoyé                           cible ≥ 90 %
  Faux refus    question couverte par le corpus, mais aucun résultat renvoyé  cible 0
  Durée         moyenne par question

Pour le mode simple, propose aussi un seuil min_score calibré sur les scores observés.

    python ucs/uc1-demarches/pipeline/eval.py                       # tous les modes
    python ucs/uc1-demarches/pipeline/eval.py --modes simple,rerank
"""
import argparse
import json
import statistics
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from commun import RAG, chemin, conf
from search import MODES, rechercher

K = conf["recherche"]["k_final"]
PARALLELES = conf["recherche"]["questions_paralleles"]
RESULTATS = chemin("resultats")

a = argparse.ArgumentParser()
a.add_argument("--modes", default=",".join(MODES), help=f"modes à évaluer parmi {', '.join(MODES)}")
modes = a.parse_args().modes.split(",")

questions = [json.loads(l) for l in (RAG / "eval" / "questions.jsonl").read_text().splitlines()]


def evaluer(q: dict, mode: str) -> dict:
    debut = time.time()
    try:
        resultats = rechercher(q["question"], mode, K)
    except Exception as e:  # une question en erreur ne doit pas arrêter toute l'évaluation
        return {"question": q["question"], "categorie": q["categorie"], "mode": mode, "attendu": q["attendu"],
                "rang": None, "renvoyes": [], "top_score": None, "duree_s": 0, "erreur": str(e)[:200]}
    ids = [r["chunk_id"] for r in resultats]
    rang = next((i for i, c in enumerate(ids, start=1) if c in q["attendu"]), None)
    return {"question": q["question"], "categorie": q["categorie"], "mode": mode, "attendu": q["attendu"],
            "rang": rang, "renvoyes": ids, "top_score": resultats[0].get("score") if resultats else None,
            "duree_s": round(time.time() - debut, 1)}


lignes = []
for mode in modes:
    print(f"… {mode}", flush=True)
    with ThreadPoolExecutor(PARALLELES) as pool:
        lignes += list(pool.map(lambda q: evaluer(q, mode), questions))
RESULTATS.write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in lignes))


# ---------- Tableau par mode ----------

def pct(n, d):
    return f"{100 * n / d:.0f} %" if d else "—"


par_mode = defaultdict(list)
for l in lignes:
    par_mode[l["mode"]].append(l)

print(f"\n{len(questions)} questions ({sum(1 for q in questions if q['attendu'])} couvertes, "
      f"{sum(1 for q in questions if not q['attendu'])} hors corpus) — k = {K}\n")
print(f"{'mode':9} {'Rappel@' + str(K):>9} {'MRR':>6} {'Refus OK':>9} {'Faux refus':>11} {'Durée':>7}")
for mode in modes:
    ls = par_mode[mode]
    couvertes = [l for l in ls if l["attendu"]]
    hors = [l for l in ls if not l["attendu"]]
    rappel = sum(1 for l in couvertes if l["rang"])
    mrr = statistics.mean(1 / l["rang"] if l["rang"] else 0 for l in couvertes)
    refus_ok = sum(1 for l in hors if not l["renvoyes"])
    faux_refus = sum(1 for l in couvertes if not l["renvoyes"])
    duree = statistics.mean(l["duree_s"] for l in ls)
    print(f"{mode:9} {pct(rappel, len(couvertes)):>9} {mrr:6.2f} {pct(refus_ok, len(hors)):>9} {faux_refus:>11} {duree:6.1f}s")

print(f"cibles    {'≥ 95 %':>9} {'≥ 0,8':>6} {'≥ 90 %':>9} {'0':>11}")
erreurs = [l for l in lignes if l.get("erreur")]
if erreurs:
    print(f"⚠ {len(erreurs)} question(s) en erreur (comptées comme échecs) : {erreurs[0]['erreur']}")


# ---------- Échecs, pour comprendre ----------

for mode in modes:
    rates = [l for l in par_mode[mode] if (l["attendu"] and not l["rang"]) or (not l["attendu"] and l["renvoyes"])]
    if rates and mode in ("simple", "rerank", modes[-1]):
        print(f"\nÉchecs {mode} :")
        for l in rates:
            quoi = "non trouvé" if l["attendu"] else f"hors corpus, {len(l['renvoyes'])} résultat(s) renvoyé(s)"
            print(f"  ✗ [{l['categorie']}] {l['question'][:70]} — {quoi}")


# ---------- Calibrage du seuil cosinus (mode simple) ----------

if "simple" in modes:
    simple = par_mode["simple"]
    bons = [l["top_score"] for l in simple if l["attendu"] and l["rang"] == 1]
    hors = [l["top_score"] for l in simple if not l["attendu"]]
    if bons and hors:
        seuil = round(max(hors) + 0.005, 3)
        perdus = sum(1 for s in bons if s < seuil)
        print(f"\nSeuil cosinus (mode simple) : meilleur score hors corpus {max(hors):.3f}, "
              f"bonnes réponses de {min(bons):.3f} à {max(bons):.3f}")
        print(f"  min_score = {seuil} refuserait tout le hors corpus mais perdrait {perdus}/{len(bons)} bonnes réponses")
