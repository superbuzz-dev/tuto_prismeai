"""M2 / tech2 — Créer (ou mettre à jour) l'agent décrit par agent.yml + AGENT.md, puis le publier.

    python M2/tech2/creer_agent.py

Pour changer l'agent : modifier agent.yml ou AGENT.md, puis relancer le script.
"""
import os
from pathlib import Path

import yaml
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

# Lire la définition : agent.yml (réglages) + AGENT.md (le prompt)
dossier = Path(__file__).parent
config = yaml.safe_load((dossier / "agent.yml").read_text(encoding="utf-8"))
config["instructions"] = (dossier / "AGENT.md").read_text(encoding="utf-8")

# Déjà là ? On le met à jour ; sinon on le crée.
agent = next((a for a in client.agents.list() if a["name"] == config["name"]), None)

if agent is None:
    agent = client.agents.create(**config)
    print("Agent créé :", agent["id"])
else:
    agent = client.agents.update(agent["id"], **config)
    print("Agent mis à jour :", agent["id"])

# Publish
client.agents.publish(agent["id"])
print("Agent publié")
