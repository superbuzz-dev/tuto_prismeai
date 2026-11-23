"""M0 — Premier script : lister ses agents avec le SDK Python.

    python M0/lister_agents.py

Pour déboguer : poser un point d'arrêt sur la ligne « for agent in agents » (VS Code : F9 puis F5 ;
PyCharm : clic dans la marge puis Debug) et inspecter la variable `agents`.
"""
import os
import sys

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()   # lit .env (URL de l'API + jeton), jamais commité

url = os.environ.get("PRISMEAI_API_URL")
jeton = os.environ.get("PRISMEAI_ACCESS_TOKEN")
if not url or not jeton:
    sys.exit("Remplir PRISMEAI_API_URL et PRISMEAI_ACCESS_TOKEN dans .env (cp .env.example .env)")

client = PrismeAI(bearer_token=jeton, base_url=url.rstrip("/"))

try:
    agents = list(client.agents.list())
except Exception as e:  # noqa: BLE001 — on veut un message clair, quelle que soit l'erreur
    sys.exit(f"Appel refusé : {e}\n→ vérifier l'URL (se termine par /v2) et la validité du jeton")

print(f"{len(agents)} agent(s) visibles :")
for agent in agents:
    print(f"  {agent['id']:40} {agent.get('profile', ''):13} {agent['name']}")
