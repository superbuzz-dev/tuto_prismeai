"""M5 / tech2 — Déployer tout le module depuis les fichiers : la collection (collection.yml),
puis l'agent (agent.yml + AGENT.md), relié au serveur MCP de la collection.

    python M5/tech2/deployer.py

Relançable autant de fois qu'on veut : ce qui existe est gardé ou mis à jour, rien n'est créé en double.
La clé API de l'agent est recréée à chaque déploiement : son secret n'est lisible qu'à la création.
"""
import csv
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
http = httpx.Client(          # Collections n'est pas dans le SDK : API REST
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=60,
)
API = "/workspaces/slug:ai-collection-v3/webhooks/v1/collections"
dossier = Path(__file__).parent


def collection_par_nom(nom):
    return next((c for c in http.get(API).json()["items"] if c["name"] == nom), None)


# ---------------------------------------------------------------- 1. La collection (collection.yml)
definition = yaml.safe_load((dossier / "collection.yml").read_text(encoding="utf-8"))
fichier_csv = dossier / definition.pop("donnees")

collection = collection_par_nom(definition["name"])

if collection is None:
    r = http.post(API, json=definition)
    r.raise_for_status()
    cid = r.json()["collection_id"]
    print("Collection créée :", cid)

    with fichier_csv.open(encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))
    for ligne in lignes:                       # le CSV ne contient que du texte : convertir les entiers
        for colonne, regle in definition["properties"].items():
            if regle["type"] == "integer":
                ligne[colonne] = int(ligne[colonne])
    http.post(f"{API}/{cid}/data", json={"records": lignes}).raise_for_status()
    print(f"  {len(lignes)} enregistrements importés depuis {fichier_csv.name}")
else:
    cid = collection["coll_id"]
    print("Collection déjà existante :", cid)
    if collection["schema"].keys() != definition["properties"].keys():
        print("  ATTENTION : colonnes différentes de collection.yml — non modifiées")

# ---------------------------------------------------------------- 2. L'agent (agent.yml + AGENT.md)
config = yaml.safe_load((dossier / "agent.yml").read_text(encoding="utf-8"))
outils = config.pop("tools", [])
config["instructions"] = (dossier / "AGENT.md").read_text(encoding="utf-8")

agent = next((a for a in client.agents.list() if a["name"] == config["name"]), None)

if agent is None:
    agent = client.agents.create(**config)
    print("Agent créé :", agent["id"])
# Toujours un update : agents.create ignore tool_permissions
agent = client.agents.update(agent["id"], **config)
print("Agent à jour :", agent["id"])

# Les outils : pas de tools.update dans le SDK → on supprime l'ancien du même nom, puis on recrée.
existants = {t["name"]: t for t in client.tools.list(agent["id"]) if "id" in t}   # sans id = outil système (memory)
for outil in outils:
    if "collection" in outil:
        # Le serveur MCP de la collection + une clé API neuve (on remplace l'ancienne du même slug)
        c = collection_par_nom(outil.pop("collection"))
        slug = "agent-" + config["name"].lower().split("_")[0] + "-" + outil["name"]   # ex. agent-m5-equipements
        http.delete(f"{API}/{c['coll_id']}/api-keys/{slug}")                           # 404 si absente : sans effet
        r = http.post(f"{API}/{c['coll_id']}/api-keys", json={
            "name": f"Agent {config['name']}", "slug": slug,
            "permissions": outil.pop("cle"), "expiresAt": "2027-12-31T00:00:00Z",
        })
        r.raise_for_status()
        outil["server"] = f"{os.environ['PRISMEAI_API_URL'].rstrip('/')}{API}/{c['coll_id']}/mcp"
        outil["headers"] = {"Authorization": f"Bearer {r.json()['secret']}"}
    if outil["name"] in existants:
        client.tools.delete(agent["id"], existants[outil["name"]]["id"])
    client.tools.create(agent["id"], **outil)
    print("  outil :", outil["name"])

# Publish
client.agents.publish(agent["id"])
print("Agent publié")

# ---------------------------------------------------------------- 3. Une question pour vérifier (lecture)
reponse = client.agents.messages.send(
    agent["id"],
    message={"parts": [{"text": "Quelles piscines y a-t-il dans le 8e ?"}]},
)
print("\n" + reponse["task"]["output"]["messages"][-1]["parts"][0]["text"])
