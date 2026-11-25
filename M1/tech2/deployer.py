"""M1 / tech2 — Déployer le workspace décrit dans workspace/ (index.yml) : import d'une archive zip.

    python M1/tech2/deployer.py              # crée ou met à jour « Formation Prisme.ai_yml »
    python M1/tech2/deployer.py --ecrire     # … et écrit son id dans .env (WORKSPACE_ID)

Deuxième façon de créer un workspace : non pas « POST /workspaces {name, description} » (creer_workspace.py),
mais importer ses fichiers, au format d'un export de la console (un dossier racine, index.yml dedans) :
    POST /workspaces/import          → crée un workspace
    POST /workspaces/{id}/import     → met à jour celui qui existe (relançable)
Modifier index.yml, relancer : la plateforme suit les fichiers.
"""
import io
import os
import sys
import zipfile
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv, set_key

load_dotenv()

http = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=60,
)
dossier = Path(__file__).parent / "workspace"
nom = yaml.safe_load((dossier / "index.yml").read_text(encoding="utf-8"))["name"]

# 1. L'archive : tous les fichiers de workspace/, sous un dossier racine (sinon « no index.yml »)
archive = io.BytesIO()
with zipfile.ZipFile(archive, "w") as z:
    for fichier in dossier.rglob("*"):
        if fichier.is_file():
            z.write(fichier, Path("workspace") / fichier.relative_to(dossier))

# 2. Importer : mise à jour si un workspace porte déjà ce nom, création sinon
existant = next((w for w in http.get("/workspaces", params={"limit": 100}).json() if w["name"] == nom), None)
url = f"/workspaces/{existant['id']}/import" if existant else "/workspaces/import"
r = http.post(url, files={"archive": ("workspace.zip", archive.getvalue(), "application/zip")})
if r.status_code == 429:           # créations et imports sont limités en fréquence
    sys.exit(f"Trop de requêtes : relancer dans {r.json().get('details', {}).get('retryAfter', 60)} s")
r.raise_for_status()
resultat = r.json()
ws = resultat["workspace"]
print("Workspace", "mis à jour :" if existant else "créé :", ws["id"], ws["name"])
print("  importé :", ", ".join(resultat["imported"]) or "rien", "| erreurs :", resultat["errors"] or "aucune")

if "--ecrire" in sys.argv:
    set_key(".env", "WORKSPACE_ID", ws["id"])
    print("WORKSPACE_ID =", ws["id"])
