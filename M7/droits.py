"""M7 — Les droits (ACL) : qui peut utiliser, qui peut gérer chaque agent de la chaîne de frais.

    python M7/creer_agents.py    # d'abord : les 4 agents
    python M7/droits.py

2 rôles sur un agent : admin (gérer l'agent) et user (utiliser l'agent).
frais-admin gère tous les agents ; frais-utilisateurs n'utilise que l'orchestrateur,
les sous-agents travaillent en coulisses. Un membre de frais-utilisateurs qui ouvre directement
« M7_Frais - Contrôleur_code » doit être refusé.
Les deux groupes sont des groupes de l'organisation (alten-dev), créés dans Govern ; id = <org>:<groupe>.
owner est réservé au créateur de l'agent : il ne s'accorde pas.
"""
import os

from dotenv import load_dotenv
from prismeai import ConflictError, PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

droits = {                                   # agent → [(groupe, rôle)]
    "Extracteur": [("alten-dev:frais-admin", "admin")],
    "Contrôleur": [("alten-dev:frais-admin", "admin")],
    "Rédacteur": [("alten-dev:frais-admin", "admin")],
    "Orchestrateur": [("alten-dev:frais-admin", "admin"), ("alten-dev:frais-utilisateurs", "user")],
}

for role_agent, regles in droits.items():
    nom = f"M7_Frais - {role_agent}_code"
    agent = next(a for a in client.agents.list() if a["name"] == nom)

    # Grant access : un groupe, un rôle
    for groupe, role in regles:
        try:
            client.access.grant(agent["id"], principal_type="group", principal_id=groupe, role_slug=role)
        except ConflictError:                # déjà accordé (script relancé) : rien à faire
            pass

    print(f"\n{nom} — droits actuels :")
    for a in client.access.list(agent["id"]):
        print(f"  {a['principal_type']:6} {a.get('email') or a['principal_id']:40} {a['role_slug']}")
