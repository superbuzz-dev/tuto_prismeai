"""M3 — Recherche seule dans la base, puis réponse de l'agent : comparer sur 3 questions.

    python M3/comparer.py
    python M3/comparer.py "Combien coûte la cantine ?"

La recherche renvoie des passages (et leur score de similarité) ; l'agent en fait une réponse.
À observer : la réponse s'appuie-t-elle sur les passages du haut ? cite-t-elle la source ?
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import agent_par_nom, base_par_nom, client, demander  # noqa: E402

QUESTIONS = sys.argv[1:] or [
    "Quels documents faut-il pour refaire une carte d'identité ?",
    "Comment inscrire mon enfant à la cantine ?",
    "Qu'est-ce que le réseau Pause Fraîcheur ?",
]

c = client()
base = base_par_nom(c, "marseille-demarches-usagers") or sys.exit("Base absente : lancer M3/creer_base.py")
agent = agent_par_nom(c, "Démarches usagers") or sys.exit("Agent absent : lancer M3/deployer.py")

for q in QUESTIONS:
    print(f"\n{'=' * 80}\n> {q}\n\n-- Recherche seule (3 premiers passages)")
    for r in c.knowledge_bases.search(base["id"], query=q, limit=3).get("data", []):
        texte = " ".join((r.get("content") or [{}])[0].get("text", "").split())
        print(f"  {r.get('score', 0):.2f}  {r.get('filename') or r.get('file_id', '')}\n        {texte[:200]}…")
    reponse, _, _ = demander(c, agent["id"], q)
    print(f"\n-- Agent\n{reponse}")
