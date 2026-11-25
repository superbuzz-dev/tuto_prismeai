"""M10 / tech2 — Déployer le Rédacteur décrit par agent.yml + AGENT.md (créé ou mis à jour), puis le publier.

    python M10/tech2/deployer.py
    python M10/tech2/tester.py         # ensuite : les 3 tickets, coût et textes

Pour comparer les modèles : changer model dans agent.yml, relancer les deux scripts.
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

dossier = Path(__file__).parent
config = yaml.safe_load((dossier / "agent.yml").read_text(encoding="utf-8"))
config["instructions"] = (dossier / "AGENT.md").read_text(encoding="utf-8")

agent = next((a for a in client.agents.list() if a["name"] == config["name"]), None)
if agent is None:
    agent = client.agents.create(**config)
    print("Agent créé :", config["name"], "—", config["model"])
else:
    agent = client.agents.update(agent["id"], **config)
    print("Agent mis à jour :", config["name"], "—", config["model"])

# Un message part vers la version PUBLIÉE : sans publish, le changement de modèle ne compte pas
client.agents.publish(agent["id"])
print("Agent publié")
