"""M3 / tech2 — Déployer tout le module depuis les fichiers : la base (rag.yml), puis l'agent (agent.yml + AGENT.md).

    python M3/tech2/deployer.py

Relançable autant de fois qu'on veut : ce qui existe est gardé ou mis à jour, rien n'est créé en double.
Pour changer le module : modifier rag.yml, agent.yml ou AGENT.md, puis relancer.
"""
import os
import time
from pathlib import Path

import yaml
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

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
    # Changer l'analyse ou le découpage oblige à tout réindexer : on prévient, on ne touche à rien.
    for cle in ("parser", "chunking_strategy"):
        if base[cle] != rag[cle]:
            print(f"  ATTENTION : {cle} différent de rag.yml (base : {base[cle]}) — non modifié")

# Ajouter les documents absents de la base (comparés par nom de fichier)
presents = {d["filename"] for d in client.knowledge_bases.documents.list(base["id"])}
for chemin in documents:
    if chemin.name not in presents:
        fichier = client.files.upload(chemin)
        client.knowledge_bases.documents.add(base["id"], native_file_id=fichier["id"])
        print("  ajouté :", chemin.name)

# Attendre la fin de l'indexation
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
    print("Agent créé :", agent["id"])
else:
    agent = client.agents.update(agent["id"], **config)
    print("Agent mis à jour :", agent["id"])

# Les outils : pas de tools.update dans le SDK → on supprime l'ancien du même nom, puis on recrée.
existants = {t["name"]: t for t in client.tools.list(agent["id"]) if "id" in t}   # sans id = outil système (memory)
for outil in outils:
    if "base" in outil:
        nom_base = outil.pop("base")
        outil["vector_store_id"] = next(b["id"] for b in client.knowledge_bases.list() if b["name"] == nom_base)
    if outil["name"] in existants:
        client.tools.delete(agent["id"], existants[outil["name"]]["id"])
    client.tools.create(agent["id"], **outil)
    print("  outil :", outil["name"])

# Publish
client.agents.publish(agent["id"])
print("Agent publié")

# ---------------------------------------------------------------- 3. Une question pour vérifier
reponse = client.agents.messages.send(
    agent["id"],
    message={"parts": [{"text": "Comment inscrire mon enfant à la cantine ?"}]},
)
print("\n" + reponse["task"]["output"]["messages"][-1]["parts"][0]["text"])
