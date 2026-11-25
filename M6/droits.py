"""M6 — Les droits : qui peut ouvrir quel agent de la chaîne de frais.

    python M6/droits.py          # les agents créés par creer_agents.py (suffixe _code)
    python M6/droits.py yml      # ceux de la variante tech2/ (suffixe _yml)

frais-admin = tous les agents ; frais-utilisateurs = l'orchestrateur seul.
Un membre de frais-utilisateurs qui ouvre directement « M6_Frais - Contrôleur_… » doit être refusé.
Les deux groupes sont des groupes de l'organisation (alten-dev), créés dans la console d'administration.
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

suffixe = sys.argv[1] if len(sys.argv) > 1 else "code"
droits = {                                   # agent → [(groupe, rôle)]
    "Extracteur": [("alten-dev:frais-admin", "admin")],
    "Contrôleur": [("alten-dev:frais-admin", "admin")],
    "Rédacteur": [("alten-dev:frais-admin", "admin")],
    "Orchestrateur": [("alten-dev:frais-admin", "admin"), ("alten-dev:frais-utilisateurs", "user")],
}

for role_agent, regles in droits.items():
    nom = f"M6_Frais - {role_agent}_{suffixe}"
    agent = next(a for a in client.agents.list() if a["name"] == nom)

    # Grant access : un groupe, un rôle
    for groupe, role in regles:
        client.access.grant(agent["id"], principal_type="group", principal_id=groupe, role_slug=role)

    print(f"\n{nom} — droits actuels :")
    for a in client.access.list(agent["id"]):
        print(f"  {a['principal_type']:6} {a.get('email') or a['principal_id']:40} {a['role_slug']}")
