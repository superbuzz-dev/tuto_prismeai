"""M3 — Base Knowledges « marseille-demarches-usagers » : les 8 documents de documents/.

    python M3/creer_base.py

Uniquement les fonctions Prisme.ai : chaque fichier est déposé dans Storage puis rattaché à la base,
avec les réglages par défaut (découpage, embedding, parseur). Pas de découpage maison.
Relançable : un fichier déjà présent (même nom) n'est pas renvoyé.
"""
import mimetypes
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import base_par_nom, client  # noqa: E402

NOM = "marseille-demarches-usagers"
DOCS = Path(__file__).resolve().parent / "documents"

c = client()
kb = c.knowledge_bases
base = base_par_nom(c, NOM) or kb.create(name=NOM, description="8 documents officiels de la Ville de Marseille (M3)")
print(f"Base {NOM} : {base['id']}")

deja = {d.get("name") or d.get("filename") for d in kb.documents.list(base["id"], limit=200)}
for f in sorted(DOCS.iterdir()):
    if f.name in deja:
        print("  déjà présent :", f.name)
        continue
    fichier = c.files.upload(f, filename=f.name, content_type=mimetypes.guess_type(f.name)[0])
    kb.documents.add(base["id"], native_file_id=fichier["id"])
    print("  ajouté :", f.name)
    time.sleep(1)   # ménage le serveur (429 sinon)

print("Indexation…", end="", flush=True)
for _ in range(60):
    n = kb.get(base["id"]).get("document_counts") or {}
    if n.get("queued", 0) + n.get("in_progress", 0) == 0:
        break
    print(".", end="", flush=True)
    time.sleep(5)
print(f"\n{n.get('completed')} documents prêts, {n.get('failed')} en échec")
