"""M14 — Vérifier que l'agent aide le novice ET que chaque badge dit vrai.

    python M14/tester.py           # les 6 cas de test
    python M14/tester.py 3         # un seul cas (numéro)

Pour chaque question : la réponse, les badges affichés, les outils réellement appelés (task.tool_calls).
Contrôle : un badge 📘 / 💡 / 🛟 sans l'appel de sa source = badge menteur ; un appel sans le badge = origine cachée.
"""
import os
import sys

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
agent = next(a for a in client.agents.list() if a["name"] == "M14_Démarches Marseille_code")

# badge → outil qui en est la source (🧭 vient des instructions : pas d'outil)
SOURCES = {"📘": "guide_agent", "💡": "exemples", "🛟": "delegate_support_prisme"}
BADGES = ["🧭", *SOURCES]

# (question, badges attendus)
CAS = [
    ("aide", {"🧭"}),
    ("Comment bien formuler ma question pour avoir une réponse précise ?", {"📘"}),
    ("Donne-moi des exemples de questions à te poser.", {"💡"}),
    ("Dans le chat Prisme.ai, comment je retrouve une ancienne conversation ?", {"🛟"}),
    ("Quelles pièces fournir pour refaire une carte d'identité perdue ?", set()),     # métier : aucun badge
    ("Je suis perdu, je ne sais pas quoi te demander.", {"🧭"}),
]

choix = [int(sys.argv[1])] if len(sys.argv) > 1 else range(1, len(CAS) + 1)
bilan = []
for n in choix:
    question, attendus = CAS[n - 1]
    task = client.agents.messages.send(agent["id"], message={"role": "user", "parts": [{"text": question}]})["task"]
    texte = task["output"]["messages"][-1]["parts"][0].get("text", "")
    outils = sorted({appel.get("name", "?") for appel in task.get("tool_calls", [])})
    vus = {b for b in BADGES if b in texte}

    erreurs = []
    for badge, source in SOURCES.items():
        appele = any(source in o for o in outils)
        if badge in vus and not appele:
            erreurs.append(f"{badge} affiché sans appel à {source}")
        if appele and badge not in vus:
            erreurs.append(f"{source} appelé sans le badge {badge}")
    if not attendus and vus:
        erreurs.append("badge sur une réponse métier")
    if attendus - vus:
        erreurs.append(f"badge attendu absent : {' '.join(attendus - vus)}")

    print(f"\n=== Cas {n} : {question}")
    print(texte)
    print(f"--- badges : {' '.join(sorted(vus)) or 'aucun'} | outils : {', '.join(outils) or 'aucun'}")
    print("--- OK" if not erreurs else "--- KO : " + " ; ".join(erreurs))
    bilan.append(not erreurs)

print(f"\nBilan : {sum(bilan)} / {len(bilan)} cas OK")
