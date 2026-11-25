"""M8 — Pousser l'automatisation (webhook) « M8_demander_code » dans le workspace, reliée à un agent publié.

    python M8/creer_agent.py                            # d'abord : la base et l'agent
    python M8/creer_webhook.py                               # agent « M8_Démarches_code »
    python M8/creer_webhook.py "M5_Équipements_code"         # variante : une autre source (agent publié de M5)

Le webhook est public (appelé sans jeton) : pour parler à l'agent, il utilise une clé API de cet agent
(lecture seule, limitée à lui), rangée dans un secret du workspace. Le secret n'est donné qu'à la création
de la clé : on la recrée donc à chaque déploiement.
Le SDK couvre les agents, pas les automatisations ni les clés : on passe par l'API REST (httpx).
"""
import os
import sys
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
slug = "M8_demander_code"
secret = "M8_cle_agent_code"

nom_agent = sys.argv[1] if len(sys.argv) > 1 else "M8_Démarches_code"
agent = next(a for a in client.agents.list() if a["name"] == nom_agent)

# 1. Une clé API de l'agent (droit : lire = lui envoyer des messages) → secret du workspace
cles = f"/workspaces/slug:agent-factory/webhooks/v1/agents/{agent['id']}/api-keys"
http.delete(f"{cles}/m8-webhook-code")                 # l'ancienne, si elle existe
r = http.post(cles, json={
    "name": "M8 webhook (code)",
    "slug": "m8-webhook-code",
    "permissions": ["agents:read"],
    "expiresAt": "2027-12-31T00:00:00Z",
})
r.raise_for_status()
http.patch(f"/workspaces/{ws}/security/secrets", json={secret: {"value": r.json()["apiKey"]}}).raise_for_status()
print(f"Clé API de l'agent créée, rangée dans le secret {secret}")

# L'automatisation lit le secret à travers la config : config.<secret> = '{{secret.<secret>}}'
# (PATCH /config REMPLACE toute la config : on relit, on ajoute, on réécrit)
config = http.get(f"/workspaces/{ws}/config").json().get("value") or {}
config[secret] = "{{secret.%s}}" % secret
http.patch(f"/workspaces/{ws}/config", json={"value": config}).raise_for_status()

# 2. L'automatisation, avec son slug, son nom, l'agent à appeler et le secret à utiliser
texte = (Path(__file__).parent / "automatisation" / "demander.yml").read_text(encoding="utf-8")
for cle, valeur in {"SLUG": slug, "NOM": "M8_Demander à l'agent_code", "AGENT_ID": agent["id"], "SECRET": secret}.items():
    texte = texte.replace(cle, valeur)
automatisation = yaml.safe_load(texte)

# Créer, ou mettre à jour si elle existe déjà
if http.get(f"/workspaces/{ws}/automations/{slug}").status_code == 200:
    r = http.patch(f"/workspaces/{ws}/automations/{slug}", json=automatisation)
    print("Automatisation mise à jour :", slug)
else:
    r = http.post(f"/workspaces/{ws}/automations", json=automatisation)
    print("Automatisation créée :", slug)
r.raise_for_status()

print("Agent appelé :", nom_agent, agent["id"])
print(f"URL : {os.environ['PRISMEAI_API_URL'].rstrip('/')}/workspaces/{ws}/webhooks/{slug}")
