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
outils = config.pop("tools", [])
config["instructions"] = (dossier / "AGENT.md").read_text(encoding="utf-8")

# Déjà là ? On le met à jour ; sinon on le crée.
agent = next((a for a in client.agents.list() if a["name"] == config["name"]), None)

if agent is None:
    agent = client.agents.create(**config)
    print("Agent créé :", agent["id"])
else:
    agent = client.agents.update(agent["id"], **config)
    print("Agent mis à jour :", agent["id"])

# Les outils : pas de tools.update dans le SDK → on supprime l'ancien du même nom, puis on recrée.
existants = {t["name"]: t for t in client.tools.list(agent["id"]) if "id" in t}   # sans id = outil système (memory)
for outil in outils:
    if "base" in outil:
        nom_base = outil.pop("base")
        outil["vector_store_id"] = next(b["id"] for b in client.knowledge_bases.list() if b["name"] == nom_base)
    if outil["name"] in existants:
        client.tools.delete(agent["id"], existants[outil["name"]]["id"])
    client.tools.create(agent["id"], **outil)
    print("  outil :", outil["name"])

# Publish
client.agents.publish(agent["id"])
print("Agent publié")

# Une question pour vérifier
reponse = client.agents.messages.send(agent["id"], message={"parts": [{"text": "Comment publier un agent ?"}]})
print(reponse["task"]["output"]["messages"][-1]["parts"][0]["text"])
