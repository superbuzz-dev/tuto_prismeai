"""M7 / tech2 — Déployer tout le module depuis les fichiers : la base (rag.yml), l'agent (agent.yml + AGENT.md),
puis le webhook (webhook.yml → automatisation/demander.yml).

    python M7/tech2/deployer.py
    python M7/appeler.py --yml "Comment inscrire mon enfant à la cantine ?"   # ensuite : l'appel

Relançable autant de fois qu'on veut : ce qui existe est gardé ou mis à jour, rien n'est créé en double
(sauf la clé API de l'agent, recréée à chaque fois : son secret n'est lisible qu'à la création).
"""
import os
import time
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
dossier = Path(__file__).parent

# ---------------------------------------------------------------- 1. La base (rag.yml)
rag = yaml.safe_load((dossier / "rag.yml").read_text(encoding="utf-8"))
documents = sorted((dossier / rag.pop("documents")).iterdir())

base = next((b for b in client.knowledge_bases.list() if b["name"] == rag["name"]), None)
if base is None:
    base = client.knowledge_bases.create(**rag)
    print("Base créée :", base["id"])
else:
    print("Base déjà existante :", base["id"])

# Ajouter les documents absents de la base (comparés par nom de fichier)
presents = {d["filename"] for d in client.knowledge_bases.documents.list(base["id"])}
for chemin in documents:
    if chemin.name not in presents:
        fichier = client.files.upload(chemin)
        client.knowledge_bases.documents.add(base["id"], native_file_id=fichier["id"])
        print("  ajouté :", chemin.name)

while True:
    compte = client.knowledge_bases.get(base["id"])["document_counts"]
    print(f"  indexés : {compte['completed']} / {compte['total']}  (en échec : {compte['failed']})")
    if compte["queued"] + compte["in_progress"] == 0:
        break
    time.sleep(10)

# ---------------------------------------------------------------- 2. L'agent (agent.yml + AGENT.md)
config = yaml.safe_load((dossier / "agent.yml").read_text(encoding="utf-8"))
outils = config.pop("tools", [])
config["instructions"] = (dossier / "AGENT.md").read_text(encoding="utf-8")

agent = next((a for a in client.agents.list() if a["name"] == config["name"]), None)
if agent is None:
    agent = client.agents.create(**config)
    print("Agent créé :", config["name"])
else:
    agent = client.agents.update(agent["id"], **config)
    print("Agent mis à jour :", config["name"])

# Les outils : pas de tools.update dans le SDK → on supprime l'ancien du même nom, puis on recrée.
existants = {t["name"]: t for t in client.tools.list(agent["id"]) if "id" in t}   # sans id = outil système (memory)
for outil in outils:
    nom_base = outil.pop("base")
    outil["vector_store_id"] = next(b["id"] for b in client.knowledge_bases.list() if b["name"] == nom_base)
    if outil["name"] in existants:
        client.tools.delete(agent["id"], existants[outil["name"]]["id"])
    client.tools.create(agent["id"], **outil)
    print("  outil :", outil["name"])

client.agents.publish(agent["id"])
print("  publié")

# ---------------------------------------------------------------- 3. Le webhook (webhook.yml)
webhook = yaml.safe_load((dossier / "webhook.yml").read_text(encoding="utf-8"))
appele = next(a for a in client.agents.list() if a["name"] == webhook["agent"])
secret = webhook["secret"]

# Une clé API de l'agent appelé → secret du workspace → lu par l'automatisation via la config
cles = f"/workspaces/slug:agent-factory/webhooks/v1/agents/{appele['id']}/api-keys"
http.delete(f"{cles}/m7-webhook-yml")
r = http.post(cles, json={"name": "M7 webhook (yml)", "slug": "m7-webhook-yml",
                          "permissions": ["agents:read"], "expiresAt": "2027-12-31T00:00:00Z"})
r.raise_for_status()
http.patch(f"/workspaces/{ws}/security/secrets", json={secret: {"value": r.json()["apiKey"]}}).raise_for_status()
valeurs = http.get(f"/workspaces/{ws}/config").json().get("value") or {}
valeurs[secret] = "{{secret.%s}}" % secret
http.patch(f"/workspaces/{ws}/config", json={"value": valeurs}).raise_for_status()
print(f"Clé API de {webhook['agent']} rangée dans le secret {secret}")

# L'automatisation : le DSUL commun, avec le slug, le nom, l'agent et le secret de webhook.yml
texte = (dossier / webhook["automatisation"]).read_text(encoding="utf-8")
for cle, valeur in {"SLUG": webhook["slug"], "NOM": webhook["name"], "AGENT_ID": appele["id"], "SECRET": secret}.items():
    texte = texte.replace(cle, valeur)
automatisation = yaml.safe_load(texte)

slug = webhook["slug"]
if http.get(f"/workspaces/{ws}/automations/{slug}").status_code == 200:
    r = http.patch(f"/workspaces/{ws}/automations/{slug}", json=automatisation)
    print("Automatisation mise à jour :", slug)
else:
    r = http.post(f"/workspaces/{ws}/automations", json=automatisation)
    print("Automatisation créée :", slug)
r.raise_for_status()
print(f"URL : {os.environ['PRISMEAI_API_URL'].rstrip('/')}/workspaces/{ws}/webhooks/{slug}")
