"""Bonus — Créer la source et l'agent que la page appellera :
la base « Bonus_rag_vdm_code » (les 8 documents de M3/documents/) et l'agent publié « Bonus_Démarches_code ».

    python bonus_app_web/creer_agent.py
    python bonus_app_web/deployer.py        # ensuite : l'automatisation et la page

Même base et même agent qu'en M3, mais propres au bonus : il ne dépend d'aucun autre.
L'agent DOIT être publié : l'automatisation de la page l'appelle par l'API des agents (sinon 403).
"""
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

theme = "App web"   # thème du module : son filtre dans l'Explorer de Secure Chat

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

# ---------------------------------------------------------------- 1. La base de connaissances
nom_base = "Bonus_rag_vdm_code"
base = next((b for b in client.knowledge_bases.list() if b["name"] == nom_base), None)

if base is None:
    # Create a knowledge base (réglages du preset « Qualité »), puis y ajouter les 8 documents
    base = client.knowledge_bases.create(
        name=nom_base,
        description="Démarches de la Ville de Marseille : 8 documents officiels",
        parser="unstructured",
        chunking_strategy={"type": "semantic", "semantic": {"min_tokens": 500, "max_tokens": 2000}},
    )
    print("Base créée :", base["id"])
    for chemin in sorted((Path(__file__).parent.parent / "M3" / "documents").iterdir()):
        fichier = client.files.upload(chemin)
        client.knowledge_bases.documents.add(base["id"], native_file_id=fichier["id"])
        print("  ajouté :", chemin.name)
else:
    print("Base déjà existante :", base["id"])

# Attendre la fin de l'indexation
while True:
    compte = client.knowledge_bases.get(base["id"])["document_counts"]
    print(f"  indexés : {compte['completed']} / {compte['total']}  (en échec : {compte['failed']})")
    if compte["queued"] + compte["in_progress"] == 0:
        break
    time.sleep(10)

# ---------------------------------------------------------------- 2. L'agent
nom = "Bonus_Démarches_code"
agent = next((a for a in client.agents.list() if a["name"] == nom), None)

if agent is None:
    # Create an agent
    agent = client.agents.create(
        name=nom,
        description="Répond aux questions des habitants sur les démarches de la Ville de Marseille",
        profile="simple",
        model="claude-haiku-5-5",
        temperature=0,
        instructions=(
            "Tu réponds aux habitants de Marseille sur leurs démarches administratives.\n"
            "- Cherche toujours dans les documents de la Ville (outil demarches_marseille) avant de répondre.\n"
            "- Réponds en quelques phrases, en citant le document utilisé.\n"
            "- Si les documents ne contiennent pas la réponse, dis-le et oriente vers marseille.fr."
        ),
    )
    # Add a tool : la recherche dans la base
    client.tools.create(
        agent["id"],
        type="file_search",
        name="demarches_marseille",
        description="Documents officiels de la Ville de Marseille : identité, état civil, élections, "
                    "école, cantine, périscolaire, subventions aux associations, Pause Fraîcheur.",
        vector_store_id=base["id"],
        max_num_results=5,
    )
    print("Agent créé :", agent["id"])
else:
    print("Agent déjà existant :", agent["id"])

# Thème : étiquette sur la carte (category) et filtre au-dessus de la grille (tags) dans l'Explorer de Secure Chat
client.agents.update(agent["id"], category=theme, tags=[theme])

# Publish : obligatoire pour être appelé depuis une automatisation
client.agents.publish(agent["id"])
print("Agent publié")
