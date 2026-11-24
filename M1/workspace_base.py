"""M1 — Créer le workspace de base (vide), en version la plus courte.

    python M1/workspace_base.py

Le SDK Python (prismeai-sdk-agents) couvre les agents et Knowledges, pas les workspaces :
on appelle donc directement l'API REST avec httpx. Le workspace créé est vide
(aucune automatisation, page ni app). Version complète (lister, --ecrire, --supprimer) : workspace.py.
"""
import os

import httpx
from dotenv import load_dotenv

load_dotenv()  # PRISMEAI_API_URL et PRISMEAI_ACCESS_TOKEN depuis .env

api = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
)

nom = "Formation Prisme.ai_code"

# Déjà là ? On ne crée pas de doublon.
existants = api.get("/workspaces", params={"limit": 200}).json()
workspace = next((w for w in existants if w["name"] == nom), None)

if workspace is None:
    workspace = api.post("/workspaces", json={"name": nom}).json()
    print("Workspace créé :", workspace["id"], workspace["name"])
else:
    print("Workspace déjà existant :", workspace["id"], workspace["name"])
