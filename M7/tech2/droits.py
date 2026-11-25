"""M7 / tech2 — Appliquer la section access: de chaque agents/<nom>/agent.yml.

    python M7/tech2/deployer.py      # d'abord : les agents doivent exister
    python M7/tech2/droits.py                         # les 4 agents
    python M7/tech2/droits.py frais-orchestrateur     # un seul

Dans agent.yml :
    access:
      - type: group                     # group ou user
        id: alten-dev:frais-admin       # <org>:<groupe>, ou id d'utilisateur
        role: admin                     # admin (gérer) ou user (utiliser) ; owner ne s'accorde pas
Pour chaque ligne : client.access.grant, puis client.access.list affiche les droits de l'agent.
"""
import os
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv
from prismeai import ConflictError, PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

dossiers = sorted((Path(__file__).parent / "agents").iterdir())
if len(sys.argv) > 1:
    dossiers = [d for d in dossiers if d.name in sys.argv[1:]]

for dossier in dossiers:
    config = yaml.safe_load((dossier / "agent.yml").read_text(encoding="utf-8"))
    agent = next(a for a in client.agents.list() if a["name"] == config["name"])

    # Grant access : une ligne de access: = un principal (groupe ou utilisateur), un rôle
    for regle in config.get("access", []):
        try:
            client.access.grant(agent["id"], principal_type=regle["type"], principal_id=regle["id"], role_slug=regle["role"])
        except ConflictError:                # déjà accordé (script relancé) : rien à faire
            pass

    print(f"\n{config['name']} — droits actuels :")
    for a in client.access.list(agent["id"]):
        print(f"  {a['principal_type']:6} {a.get('email') or a['principal_id']:40} {a['role_slug']}")
