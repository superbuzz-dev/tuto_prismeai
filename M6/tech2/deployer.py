"""M6 / tech2 — Déployer toute la chaîne de frais depuis les fichiers : agents/<nom>/agent.yml + AGENT.md.

    python M6/tech2/deployer.py
    python M6/tester.py yml          # ensuite : les 3 tickets

Ordre : les sous-agents d'abord (sans sub_agents), puis l'orchestrateur, qui les désigne par leur nom.
Relançable autant de fois qu'on veut : ce qui existe est mis à jour, rien n'est créé en double.
Dans agent.yml, toutes les clés sont passées à client.agents.create / update, sauf publish, sub_agents et access.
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

# Lire les 4 dossiers ; les agents sans sub_agents passent en premier
definitions = []
for dossier in sorted((Path(__file__).parent / "agents").iterdir()):
    config = yaml.safe_load((dossier / "agent.yml").read_text(encoding="utf-8"))
    config["instructions"] = (dossier / "AGENT.md").read_text(encoding="utf-8")
    definitions.append(config)
definitions.sort(key=lambda d: "sub_agents" in d)

for config in definitions:
    publier = config.pop("publish", False)
    droits = config.pop("access", [])

    # Sous-agents : nom → {agent_id, name (nom d'outil cité par le prompt), description}
    if "sub_agents" in config:
        par_nom = {a["name"]: a for a in client.agents.list()}
        config["sub_agents"] = [
            {"agent_id": par_nom[s["agent"]]["id"], "name": s["outil"], "description": par_nom[s["agent"]]["description"]}
            for s in config["sub_agents"]
        ]

    agent = next((a for a in client.agents.list() if a["name"] == config["name"]), None)
    if agent is None:
        agent = client.agents.create(**config)
        print("Agent créé :", config["name"])
    else:
        agent = client.agents.update(agent["id"], **config)
        print("Agent mis à jour :", config["name"])

    # Droits : un groupe de l'organisation, un rôle
    for regle in droits:
        client.access.grant(agent["id"], principal_type=regle["type"], principal_id=regle["id"], role_slug=regle["role"])
        print(f"  droit : {regle['id']} → {regle['role']}")

    if publier:
        client.agents.publish(agent["id"])
        print("  publié")
