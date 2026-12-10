"""M14 — Créer les deux bases de connaissances de l'agent M14.

    python M14/creer_bases.py

- « M14_rag_vdm_code » : les 8 documents officiels de M3/documents (le métier de l'agent) ;
- « M14_guide_code »   : le guide utilisateur M14/guide.md (l'aide, badge 📘).

Deux bases séparées = deux outils séparés pour l'agent : on sait à coup sûr d'où vient l'information.
Relancer le script après avoir modifié guide.md remplace le guide dans sa base.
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
ici = Path(__file__).parent


def base_par_nom(nom, description):
    """Retrouve la base par son nom, ou la crée (réglages du preset « Qualité » de la console)."""
    base = next((b for b in client.knowledge_bases.list() if b["name"] == nom), None)
    if base is None:
        base = client.knowledge_bases.create(
            name=nom,
            description=description,
            parser="unstructured",
            chunking_strategy={"type": "semantic", "semantic": {"min_tokens": 500, "max_tokens": 2000}},
        )
        print("Base créée :", nom)
    else:
        print("Base déjà existante :", nom)
    return base


def attendre(base):
    """Attend la fin de l'indexation (faite par la plateforme)."""
    while True:
        compte = client.knowledge_bases.get(base["id"])["document_counts"]
        print(f"  {base['name']} indexés : {compte['completed']} / {compte['total']}  (en échec : {compte['failed']})")
        if compte["queued"] + compte["in_progress"] == 0:
            return
        time.sleep(10)


# 1. Le métier : les documents de M3 (ajoutés une seule fois)
metier = base_par_nom("M14_rag_vdm_code", "Démarches de la Ville de Marseille : 8 documents officiels")
if not list(client.knowledge_bases.documents.list(metier["id"])):
    for chemin in sorted((ici.parent / "M3" / "documents").iterdir()):
        fichier = client.files.upload(chemin)
        client.knowledge_bases.documents.add(metier["id"], native_file_id=fichier["id"])
        print("  ajouté :", chemin.name)

# 2. L'aide : le guide utilisateur, remplacé à chaque lancement (il évolue avec l'agent)
guide = base_par_nom("M14_guide_code", "Guide utilisateur de l'agent M14 Démarches Marseille")
for document in client.knowledge_bases.documents.list(guide["id"]):
    client.knowledge_bases.documents.delete(guide["id"], document["id"])
fichier = client.files.upload(ici / "guide.md")
client.knowledge_bases.documents.add(guide["id"], native_file_id=fichier["id"])
print("  guide.md (re)mis dans la base")

attendre(metier)
attendre(guide)
