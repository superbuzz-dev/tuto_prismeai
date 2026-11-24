"""M3 — Recherche seule dans la base, puis réponse de l'agent, sur 3 questions.

    python M3/comparer.py

La recherche renvoie des passages et leur score de similarité ; l'agent en fait une réponse.
À observer : l'agent s'appuie-t-il sur les passages du haut ? cite-t-il le bon document ?
"""
import os

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

base = next(b for b in client.knowledge_bases.list() if b["name"] == "M3_rag_vdm_code")
agent = next(a for a in client.agents.list() if a["name"] == "M3_Démarches usagers_code")

questions = [
    "Quels documents faut-il pour refaire une carte d'identité ?",
    "Comment inscrire mon enfant à la cantine ?",
    "Qu'est-ce que le réseau Pause Fraîcheur ?",
]

for question in questions:
    print("\n" + "=" * 80 + "\n> " + question)

    # 1. Recherche seule : les 3 passages les plus proches de la question
    print("\n-- Recherche seule")
    resultats = client.knowledge_bases.search(base["id"], query=question, limit=3)
    for r in resultats["data"]:
        print(f"  {r['score']:.2f}  {r['filename']}")

    # 2. L'agent : il fait la même recherche, puis rédige une réponse
    print("\n-- Agent")
    reponse = client.agents.messages.send(agent["id"], message={"parts": [{"text": question}]})
    print(reponse["task"]["output"]["messages"][-1]["parts"][0]["text"])
