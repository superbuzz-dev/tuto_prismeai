"""M2 — Parler à l'agent publié depuis Python, et enchaîner 2 questions dans la même conversation.

    python M2/discuter.py
    python M2/discuter.py "Comment créer un jeton d'accès ?" "Et combien de temps est-il valable ?"

La 2e question ne se comprend qu'avec la 1re : on renvoie le contextId reçu pour rester dans le fil.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import agent_par_nom, client, demander  # noqa: E402

questions = sys.argv[1:] or ["Comment ajouter une base de connaissances à un agent ?",
                             "Et comment vérifier qu'elle est bien indexée ?"]

c = client()
agent = agent_par_nom(c, "Support Prisme.ai") or sys.exit("Agent absent : lancer M2/deployer.py")

contexte = None
for q in questions:
    texte, contexte, usage = demander(c, agent["id"], q, contexte)
    print(f"\n> {q}\n{texte}\n  (conversation {contexte}, tokens {usage.get('total_tokens', '?')})")
