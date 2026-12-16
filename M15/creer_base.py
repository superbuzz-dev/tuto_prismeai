"""M15 — Créer la base de connaissances (vide) dans laquelle l'agent rédacteur range ses documents.

    python M15/creer_base.py

La base démarre vide : c'est l'agent qui la remplit, document par document, à travers le webhook
M15_integrer_document_code (voir creer_webhook.py). Réglages du preset « Qualité » de la console.
"""
import os

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
nom = "M15_rag_redaction_code"

base = next((b for b in client.knowledge_bases.list() if b["name"] == nom), None)
if base is None:
    base = client.knowledge_bases.create(
        name=nom,
        description="Documents rédigés avec l'agent M15 et versés dans la base par lui (après accord de l'utilisateur)",
        parser="unstructured",
        chunking_strategy={"type": "semantic", "semantic": {"min_tokens": 500, "max_tokens": 2000}},
    )
    print("Base créée :", nom, base["id"])
else:
    print("Base déjà existante :", nom, base["id"])

for document in client.knowledge_bases.documents.list(base["id"]):
    print(f"  {document['filename']}  ({document.get('status')})")
