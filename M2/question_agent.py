"""M2 — Envoyer un message à l'agent publié, puis enchaîner 2 questions dans une conversation.

    python M2/question_agent.py

AGENT_ID vient du .env : écrit par creer_agent.py, ou copié depuis l'URL de l'agent dans la console
(…/agent-factory/agent_…) pour interroger l'agent créé en partie A. L'agent doit être publié.
"""
import os

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
agent_id = os.environ["AGENT_ID"]

# 1. Une question
reponse = client.agents.messages.send(
    agent_id,
    message={"parts": [{"text": "Comment créer un agent ?"}]},
)
# Le texte de l'agent : dans task › output › messages (point d'arrêt ici pour voir toute la structure)
print(reponse["task"]["output"]["messages"][-1]["parts"][0]["text"], "\n")

# 2. Deux questions dans la même conversation : la 2e dit « la », elle n'a de sens qu'avec la 1re
conv = client.conversations.create(agent_id)
questions = [
    "Comment créer une base de connaissances ?",
    "Et comment la brancher à un agent ?",
]
for q in questions:
    r = client.agents.messages.send(agent_id, message={
        "parts": [{"text": q}],
        "contextId": conv["id"],            # rattache le message à la conversation
    })
    print(">", q, "\n", r["task"]["output"]["messages"][-1]["parts"][0]["text"], "\n")
