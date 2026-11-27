"""M11 — Pousser l'automatisation (webhook) « M11_comparer_code », reliée à l'agent « M11_Analyste financier_code ».

    python M11/creer_agent.py          # d'abord : l'agent
    python M11/creer_webhook.py

Même principe qu'en M8 : le webhook est public (la page Streamlit l'appelle sans jeton) ; pour parler à l'agent,
il utilise une clé API de cet agent (lecture seule, limitée à lui), rangée dans un secret du workspace.
Le secret n'est donné qu'à la création de la clé : on la recrée à chaque déploiement.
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
slug = "M11_comparer_code"
secret = "M11_cle_agent_code"

agent = next(a for a in client.agents.list() if a["name"] == "M11_Analyste financier_code")

# 1. Une clé API de l'agent → secret du workspace
cles = f"/workspaces/slug:agent-factory/webhooks/v1/agents/{agent['id']}/api-keys"
http.delete(f"{cles}/m11-webhook-code")                # l'ancienne, si elle existe
r = http.post(cles, json={
    "name": "M11 webhook (code)",
    "slug": "m11-webhook-code",
    "permissions": ["agents:read"],
    "expiresAt": "2027-12-31T00:00:00Z",
})
r.raise_for_status()
http.patch(f"/workspaces/{ws}/security/secrets", json={secret: {"value": r.json()["apiKey"]}}).raise_for_status()
print(f"Clé API de l'agent créée, rangée dans le secret {secret}")

# L'automatisation lit le secret à travers la config (PATCH /config REMPLACE tout : relire, ajouter, réécrire)
config = http.get(f"/workspaces/{ws}/config").json().get("value") or {}
config[secret] = "{{secret.%s}}" % secret
http.patch(f"/workspaces/{ws}/config", json={"value": config}).raise_for_status()

# 2. L'automatisation
texte = (Path(__file__).parent / "automatisation" / "comparer.yml").read_text(encoding="utf-8")
for cle, valeur in {"SLUG": slug, "NOM": "M11_Comparer deux documents_code", "AGENT_ID": agent["id"], "SECRET": secret}.items():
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
