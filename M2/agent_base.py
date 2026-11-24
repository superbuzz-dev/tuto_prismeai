"""M2 — Créer un agent simple avec le SDK, le publier, lui poser une question.

    python M2/agent_base.py

Mêmes appels que l'exemple du SDK : client.agents.create, client.agents.publish,
client.agents.messages.send. Relançable : si l'agent existe déjà, on le réutilise.
"""
import os

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()  # PRISMEAI_API_URL et PRISMEAI_ACCESS_TOKEN depuis .env

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

nom = "M2_Assistant simple_code"

# Déjà là ? On ne crée pas de doublon.
agent = next((a for a in client.agents.list() if a["name"] == nom), None)

if agent is None:
    # Create an agent
    agent = client.agents.create(
        name=nom,
        description="Un assistant qui répond simplement",
        profile="simple",          # le plus petit profil : pas d'outils, juste répondre
        model="claude-haiku-5-5",
        instructions="Tu es un assistant. Réponds en français, simplement, en 3 phrases maximum.",
    )
    print("Agent créé :", agent["id"])
else:
    print("Agent déjà existant :", agent["id"])

# Publish (sans publication, l'agent refuse les messages venus d'un script)
client.agents.publish(agent["id"])

# Send a message
reponse = client.agents.messages.send(
    agent["id"],
    message={"parts": [{"text": "Qu'est-ce qu'un agent IA ?"}]},
)

# Le texte de la réponse : dernier message de l'agent, première partie
print(reponse["task"]["output"]["messages"][-1]["parts"][0]["text"])
