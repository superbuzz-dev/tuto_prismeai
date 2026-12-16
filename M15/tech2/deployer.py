"""M15 / tech2 — Déployer tout le module depuis les fichiers : la base (base.yml), le webhook (webhook.yml →
automatisation/integrer.yml, commun avec la version code), puis les deux agents (agents/<nom>/agent.yml + AGENT.md).

    python M15/tech2/deployer.py
    python M15/tester.py --yml        # ensuite : le même scénario que la version code, sur les objets _yml

Ordre imposé : la base, puis le webhook (il a besoin de l'id de la base), puis les agents (ils ont besoin de la base
et de l'URL du webhook). Relançable autant de fois qu'on veut : ce qui existe est mis à jour, rien n'est créé en double.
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
http = httpx.Client(            # les automatisations ne sont pas dans le SDK : API REST
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=60,
)
api = os.environ["PRISMEAI_API_URL"].rstrip("/")
ws = os.environ["WORKSPACE_ID"]
dossier = Path(__file__).parent


def lire(chemin):
    return yaml.safe_load((dossier / chemin).read_text(encoding="utf-8"))


def base_par_nom(nom):
    return next((b for b in client.knowledge_bases.list() if b["name"] == nom), None)


# ---------------------------------------------------------------- 1. La base (base.yml), vide
definition = lire("base.yml")
base = base_par_nom(definition["name"])
if base is None:
    base = client.knowledge_bases.create(**definition)
    print("Base créée :", definition["name"])
else:
    print("Base déjà existante :", definition["name"])

# ---------------------------------------------------------------- 2. Le webhook (webhook.yml)
webhook = lire("webhook.yml")
texte = (dossier / webhook["automatisation"]).read_text(encoding="utf-8")
for cle, valeur in {"SLUG": webhook["slug"], "NOM": webhook["name"], "BASE_ID": base_par_nom(webhook["base"])["id"]}.items():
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

# ---------------------------------------------------------------- 3. Les agents (agents/<nom>/)
for chemin in sorted((dossier / "agents").iterdir()):
    config = lire(chemin / "agent.yml")
    outils = config.pop("tools", [])
    config["instructions"] = (chemin / "AGENT.md").read_text(encoding="utf-8")

    agent = next((a for a in client.agents.list() if a["name"] == config["name"]), None)
    if agent is None:
        agent = client.agents.create(**config)
        print("Agent créé :", config["name"])
    # Toujours un update : agents.create ignore tool_permissions
    agent = client.agents.update(agent["id"], **config)
    print("Agent à jour :", config["name"])

    # Les outils : pas de tools.update dans le SDK → on supprime l'ancien du même nom, puis on recrée.
    existants = {t["name"]: t for t in client.tools.list(agent["id"]) if "id" in t}   # sans id = outil système (memory)
    for outil in outils:
        if "webhook" in outil:                                   # function : slug du webhook → URL
            outil["url"] = f"{api}/workspaces/{ws}/webhooks/{outil.pop('webhook')}"
        if "base" in outil:                                      # file_search : nom de la base → id
            outil["vector_store_id"] = base_par_nom(outil.pop("base"))["id"]
        if outil["name"] in existants:
            client.tools.delete(agent["id"], existants[outil["name"]]["id"])
        client.tools.create(agent["id"], **outil)
        print("  outil :", outil["name"])

    client.agents.publish(agent["id"])
    print("  publié")
