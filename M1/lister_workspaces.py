"""M1 — Retrouver son workspace depuis Python et ranger son identifiant dans le .env.

    python M1/lister_workspaces.py                               # « Formation Prisme.ai » (créé en console)
    python M1/lister_workspaces.py "Formation Prisme.ai_code"    # un autre nom

Le SDK couvre Agent Factory et Storage, pas les workspaces du Builder : on appelle directement l'API REST,
avec le même jeton et la même URL (httpx est déjà installé, c'est une dépendance du SDK).
"""
import os
import sys

import httpx
from dotenv import load_dotenv, set_key

load_dotenv()

base = os.environ["PRISMEAI_API_URL"]
jeton = os.environ["PRISMEAI_ACCESS_TOKEN"]

# 1. Appeler l'API /workspaces
r = httpx.get(f"{base.rstrip('/')}/workspaces",
              headers={"Authorization": f"Bearer {jeton}"},
              params={"limit": 100}, timeout=30)
r.raise_for_status()            # erreur HTTP (401 jeton, 404 URL) → exception lisible

# 2. Lister nom et identifiant
for ws in r.json():
    print(ws["id"], "—", ws["name"])

# 3. Écrire WORKSPACE_ID dans le .env (lu ensuite par tous les scripts : os.environ["WORKSPACE_ID"])
nom = sys.argv[1] if len(sys.argv) > 1 else "Formation Prisme.ai"
trouves = [ws for ws in r.json() if ws["name"] == nom]
if not trouves:
    sys.exit(f"\nAucun workspace « {nom} » parmi ceux listés ci-dessus : vérifier majuscules et espaces,\n"
             "ou que le workspace console a été créé avec le compte du jeton (sinon il n'apparaît pas).\n"
             'Pour continuer avec le workspace du script : python M1/lister_workspaces.py "Formation Prisme.ai_code"')
ws_id = trouves[0]["id"]
set_key(".env", "WORKSPACE_ID", ws_id)
print(f"\nWORKSPACE_ID = {ws_id}  ({nom})")
