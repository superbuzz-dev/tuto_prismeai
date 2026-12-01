"""M1 — Créer le workspace par l'API REST, puis ranger son identifiant dans le .env.

    python M1/creer_workspace.py                                  # « Formation Prisme.ai_code »
    python M1/creer_workspace.py "Formation Prisme.ai_test"       # un autre nom
    python M1/creer_workspace.py "Formation Prisme.ai_test" "Ma description"   # nom et description

Le SDK couvre Agent Factory et Storage, pas les workspaces du Builder : on appelle directement l'API REST
(POST /workspaces), avec le même jeton et la même URL. Le workspace créé est vide (0 automatisation, 0 page,
0 app) : chaque brique arrive avec son module. S'il existe déjà, il est réutilisé (pas de doublon).
"""
import os
import sys

import httpx
from dotenv import load_dotenv, set_key

load_dotenv()

http = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=30,
)
nom = sys.argv[1] if len(sys.argv) > 1 else "Formation Prisme.ai_code"
description = sys.argv[2] if len(sys.argv) > 2 else "Formation Prisme.ai pour développeurs — version créée par code"

# 1. Déjà là ? (GET /workspaces : la liste de ses workspaces)
ws = next((w for w in http.get("/workspaces", params={"limit": 100}).json() if w["name"] == nom), None)

# 2. Sinon, le créer (POST /workspaces : name et description, rien d'autre)
if ws is None:
    r = http.post("/workspaces", json={
        "name": nom,
        "description": description,
    })
    if r.status_code == 429:       # créations limitées en fréquence
        sys.exit(f"Trop de requêtes : relancer dans {r.json().get('details', {}).get('retryAfter', 60)} s")
    r.raise_for_status()
    ws = r.json()
    print("Workspace créé :", ws["id"], nom)
else:
    print("Workspace déjà existant :", ws["id"], nom)

# 3. Vérifier qu'il est vide (GET /workspaces/{id} : automatisations, pages, apps installées)
contenu = http.get(f"/workspaces/{ws['id']}").json()
print(f"  {len(contenu.get('automations') or {})} automatisation(s), {len(contenu.get('pages') or {})} page(s), "
      f"{len(contenu.get('imports') or {})} app(s)")

# 4. WORKSPACE_ID dans le .env : lu par tous les scripts suivants
set_key(".env", "WORKSPACE_ID", ws["id"])
print("WORKSPACE_ID =", ws["id"])
