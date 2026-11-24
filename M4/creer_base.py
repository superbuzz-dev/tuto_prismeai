"""M4 — Créer la base de connaissances « M4_rag_vdm_code » avec les 8 documents de M3/documents/.

Mêmes documents et mêmes réglages qu'en M3, mais une base propre à M4 : le module ne dépend pas de M3.

    python M4/creer_base.py

Réglages = ceux du preset « Qualité » de la console (relus sur la base console M3_rag_vdm) :
analyse des fichiers par « unstructured », découpage sémantique (500 à 2000 tokens).
Tout est fait par Prisme.ai : pas de découpage ni d'embedding maison.
"""
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

nom = "M4_rag_vdm_code"
documents = sorted((Path(__file__).parent.parent / "M3" / "documents").iterdir())

# Déjà là ? On ne crée pas de doublon.
base = next((b for b in client.knowledge_bases.list() if b["name"] == nom), None)

if base is None:
    # Create a knowledge base (réglages du preset « Qualité »)
    base = client.knowledge_bases.create(
        name=nom,
        description="Démarches de la Ville de Marseille : 8 documents officiels",
        parser="unstructured",
        chunking_strategy={"type": "semantic", "semantic": {"min_tokens": 500, "max_tokens": 2000}},
    )
    print("Base créée :", base["id"])

    # Upload each file, then add it to the knowledge base
    for chemin in documents:
        fichier = client.files.upload(chemin)
        client.knowledge_bases.documents.add(base["id"], native_file_id=fichier["id"])
        print("  ajouté :", chemin.name)
else:
    print("Base déjà existante :", base["id"])

# Attendre la fin de l'indexation (découpage + embeddings, faits par la plateforme)
while True:
    compte = client.knowledge_bases.get(base["id"])["document_counts"]
    print(f"  indexés : {compte['completed']} / {compte['total']}  (en échec : {compte['failed']})")
    if compte["queued"] + compte["in_progress"] == 0:
        break
    time.sleep(10)
