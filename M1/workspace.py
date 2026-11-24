"""M1 — Retrouver (ou créer) le workspace de la formation et mettre son identifiant dans .env.

Deux workspaces, pour distinguer les deux parties du module :
  « Formation Prisme.ai »        créé à la main dans la console (partie A)
  « Formation Prisme.ai_code »   créé par ce script (partie B)

    python M1/workspace.py                     # liste ses workspaces, repère les deux
    python M1/workspace.py --ecrire            # WORKSPACE_ID = celui de la console
    python M1/workspace.py --code --ecrire     # WORKSPACE_ID = celui créé par code
    python M1/workspace.py --creer --ecrire    # crée « …_code » s'il n'existe pas, puis l'écrit
    python M1/workspace.py --supprimer         # supprime « …_code » (confirmation demandée)

Le SDK couvre les produits (agents, Knowledges…) ; les workspaces passent par l'API REST (httpx).
"""
import argparse
import os
import re
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

NOM_CONSOLE = "Formation Prisme.ai"
NOM_CODE = f"{NOM_CONSOLE}_code"
ENV = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV)

p = argparse.ArgumentParser()
p.add_argument("--code", action="store_true", help=f"viser « {NOM_CODE} » au lieu de « {NOM_CONSOLE} »")
p.add_argument("--creer", action="store_true", help=f"créer « {NOM_CODE} » s'il n'existe pas (implique --code)")
p.add_argument("--ecrire", action="store_true", help="écrire WORKSPACE_ID dans .env")
p.add_argument("--supprimer", action="store_true",
               help=f"supprimer « {NOM_CODE} » (jamais celui de la console), après confirmation")
args = p.parse_args()
if args.supprimer and (args.creer or args.ecrire):
    p.error("--supprimer ne se combine pas avec --creer ni --ecrire")
nom = NOM_CODE if (args.code or args.creer or args.supprimer) else NOM_CONSOLE

api = httpx.Client(base_url=os.environ["PRISMEAI_API_URL"].rstrip("/"), timeout=30,
                   headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"})

r = api.get("/workspaces", params={"limit": 200})
r.raise_for_status()
workspaces = sorted(r.json(), key=lambda w: w["name"].lower())
print("Mes workspaces :")
for w in workspaces:
    repere = "  ← console" if w["name"] == NOM_CONSOLE else "  ← code" if w["name"] == NOM_CODE else ""
    print(f"  {w['id']:12} {w['name']}{repere}")

ws = next((w for w in workspaces if w["name"] == nom), None)

if args.supprimer:
    if ws is None:
        sys.exit(f"\n« {NOM_CODE} » introuvable : rien à supprimer")
    reponse = input(f"\nSupprimer définitivement « {ws['name']} » ({ws['id']}) et tout son contenu ? [oui/non] ")
    if reponse.strip().lower() != "oui":
        sys.exit("Abandon : rien n'a été supprimé")
    api.delete(f"/workspaces/{ws['id']}").raise_for_status()
    print(f"Workspace supprimé : {ws['id']}")
    # Vider WORKSPACE_ID s'il pointait sur ce workspace, pour ne pas garder un identifiant mort
    texte = ENV.read_text(encoding="utf-8") if ENV.exists() else ""
    if re.search(rf"^WORKSPACE_ID={re.escape(ws['id'])}\s*$", texte, re.M):
        ENV.write_text(re.sub(r"^WORKSPACE_ID=.*$", "WORKSPACE_ID=", texte, flags=re.M), encoding="utf-8")
        print(f"WORKSPACE_ID vidé dans {ENV.name}")
    sys.exit(0)

if ws is None and args.creer:
    r = api.post("/workspaces", json={
        "name": NOM_CODE,
        "description": "Formation Prisme.ai pour développeurs (M1 → M10) — version créée par code",
    })
    r.raise_for_status()
    ws = r.json()
    print(f"\nWorkspace créé : {ws['id']}  {ws['name']}")
if ws is None:
    conseil = "le créer dans la console (partie A)" if nom == NOM_CONSOLE else "relancer avec --creer"
    sys.exit(f"\n« {nom} » introuvable : {conseil}")

print(f"\nWorkspace retenu : « {ws['name']} »  WORKSPACE_ID={ws['id']}")

# Contenu : un workspace créé par l'API est vide (aucune automatisation, page ni app).
# S'il ne l'est plus, c'est qu'on l'a rempli, par exemple en l'ouvrant dans la console.
detail = api.get(f"/workspaces/{ws['id']}")
detail.raise_for_status()
detail = detail.json()
for cle, libelle in (("automations", "automatisation(s)"), ("pages", "page(s)"), ("imports", "app(s) installée(s)")):
    elements = detail.get(cle) or {}
    print(f"  {len(elements)} {libelle}" + (f" : {', '.join(elements)}" if elements else ""))
if args.ecrire:
    texte = ENV.read_text(encoding="utf-8") if ENV.exists() else ""
    ligne = f"WORKSPACE_ID={ws['id']}"
    texte = re.sub(r"^WORKSPACE_ID=.*$", ligne, texte, flags=re.M) if re.search(r"^WORKSPACE_ID=", texte, re.M) \
        else texte.rstrip("\n") + f"\n{ligne}\n"
    ENV.write_text(texte, encoding="utf-8")
    print(f"écrit dans {ENV.name}")
