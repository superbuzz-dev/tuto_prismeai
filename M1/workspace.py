"""M1 — Retrouver le workspace « Formation Prisme.ai » et mettre son identifiant dans .env.

    python M1/workspace.py              # liste ses workspaces, repère celui de la formation
    python M1/workspace.py --ecrire     # écrit WORKSPACE_ID=… dans .env
    python M1/workspace.py --creer      # le crée s'il n'existe pas (normalement fait en console, partie A)

Le SDK couvre les produits (agents, Knowledges…) ; les workspaces passent par l'API REST (httpx).
"""
import argparse
import os
import re
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

NOM = "Formation Prisme.ai"
ENV = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV)

p = argparse.ArgumentParser()
p.add_argument("--ecrire", action="store_true", help="écrire WORKSPACE_ID dans .env")
p.add_argument("--creer", action="store_true", help=f"créer « {NOM} » s'il n'existe pas")
args = p.parse_args()

api = httpx.Client(base_url=os.environ["PRISMEAI_API_URL"].rstrip("/"), timeout=30,
                   headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"})

r = api.get("/workspaces", params={"limit": 200})
r.raise_for_status()
workspaces = r.json()
for w in workspaces:
    print(f"  {w['id']:12} {w['name']}")

ws = next((w for w in workspaces if w["name"] == NOM), None)
if ws is None and args.creer:
    r = api.post("/workspaces", json={"name": NOM, "description": "Formation Prisme.ai pour développeurs (M1 → M9)"})
    r.raise_for_status()
    ws = r.json()
    print(f"\nWorkspace créé : {ws['id']}")
if ws is None:
    sys.exit(f"\n« {NOM} » introuvable : le créer dans la console (ou relancer avec --creer)")

print(f"\nWorkspace de la formation : WORKSPACE_ID={ws['id']}")
if args.ecrire:
    texte = ENV.read_text(encoding="utf-8") if ENV.exists() else ""
    ligne = f"WORKSPACE_ID={ws['id']}"
    texte = re.sub(r"^WORKSPACE_ID=.*$", ligne, texte, flags=re.M) if "WORKSPACE_ID=" in texte \
        else texte.rstrip("\n") + f"\n{ligne}\n"
    ENV.write_text(texte, encoding="utf-8")
    print(f"écrit dans {ENV.name}")
