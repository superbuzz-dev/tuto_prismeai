"""M15 — Pousser l'automatisation (webhook) « M15_integrer_document_code » qui verse un texte dans la base.

    python M15/creer_base.py        # d'abord : la base
    python M15/creer_webhook.py     # puis (et après chaque modification de automatisation/integrer.yml)

Pas de clé API ni de secret : l'agent appelle le webhook au nom de l'utilisateur du chat, et le webhook
retransmet ce jeton à Storage (forwardWorkspaceAuth). Le SDK ne couvre pas les automatisations : REST (httpx).
"""
import os
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
http = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=60,
)
ws = os.environ["WORKSPACE_ID"]
slug = "M15_integrer_document_code"

base = next((b for b in client.knowledge_bases.list() if b["name"] == "M15_rag_redaction_code"), None)
if base is None:
    raise SystemExit("Base M15_rag_redaction_code introuvable : lancer d'abord python M15/creer_base.py")

texte = (Path(__file__).parent / "automatisation" / "integrer.yml").read_text(encoding="utf-8")
for cle, valeur in {"SLUG": slug, "NOM": "M15_Intégrer un document dans la base_code", "BASE_ID": base["id"]}.items():
    texte = texte.replace(cle, valeur)
automatisation = yaml.safe_load(texte)

if http.get(f"/workspaces/{ws}/automations/{slug}").status_code == 200:
    r = http.patch(f"/workspaces/{ws}/automations/{slug}", json=automatisation)
    print("Automatisation mise à jour :", slug)
else:
    r = http.post(f"/workspaces/{ws}/automations", json=automatisation)
    print("Automatisation créée :", slug)
r.raise_for_status()

print(f"URL : {os.environ['PRISMEAI_API_URL'].rstrip('/')}/workspaces/{ws}/webhooks/{slug}")
