"""M14 — Publier le guide utilisateur (guide.md) comme page web publique du workspace.

    python M14/creer_page.py

Une page Builder à un seul bloc RichText (markdown), lisible sans compte. L'agent donne son lien
(ligne « 🔗 Guide complet ») ; on peut aussi le mettre dans un mail, un intranet, une affiche (QR code).
Relancer le script après avoir modifié guide.md met la page à jour.
Le SDK ne couvre pas les pages : API REST (httpx), comme en M12.
"""
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv()

http = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=60,
)
ws = os.environ["WORKSPACE_ID"]
slug_page = "M14_guide_demarches_code"
guide = (Path(__file__).parent / "guide.md").read_text(encoding="utf-8")

page = {
    "slug": slug_page,
    "name": {"fr": "M14_Guide Démarches Marseille_code"},
    "description": {"fr": "Guide utilisateur de l'agent Démarches Marseille"},
    "blocks": [{
        "slug": "RichText",
        "markdown": True,                   # le texte de guide.md tel quel
        "content": {"fr": guide},
        # Les titres markdown sont peu stylés par défaut : un peu de css
        "css": """
            :block { max-width: 820px; margin: 32px auto; padding: 0 20px; font-family: system-ui, sans-serif;
                     line-height: 1.6; color: #1f2937; }
            :block h1 { font-size: 32px; color: #1d4ed8; margin-bottom: 8px; }
            :block h2 { font-size: 22px; color: #1d4ed8; margin-top: 32px; border-bottom: 2px solid #dbeafe; }
            :block ul { list-style: disc; padding-left: 24px; margin: 8px 0; }
            :block ol { list-style: decimal; padding-left: 24px; margin: 8px 0; }
            :block p { margin: 8px 0; }
            :block table { border-collapse: collapse; margin: 12px 0; }
            :block th, :block td { border: 1px solid #dbeafe; padding: 6px 12px; text-align: left; }
            :block th { background: #eff6ff; }
        """,
    }],
}

# Créer ou mettre à jour (GET/PATCH par slug)
if http.get(f"/workspaces/{ws}/pages/{slug_page}").status_code == 200:
    r = http.patch(f"/workspaces/{ws}/pages/{slug_page}", json=page)
    print("Page mise à jour :", slug_page)
else:
    r = http.post(f"/workspaces/{ws}/pages", json=page)
    print("Page créée :", slug_page)
r.raise_for_status()

# Rendre la page publique (le partage se règle sur l'id de la page, pas son slug)
http.post(f"/pages/{r.json()['id']}/permissions", json={
    "target": {"public": True},
    "permissions": {"policies": {"read": True}},
}).raise_for_status()

# URL : https://<slug du workspace>.pages.<domaine de l'instance>/fr/<slug de la page>
domaine = httpx.URL(os.environ["PRISMEAI_API_URL"]).host.removeprefix("api.")
slug_ws = http.get(f"/workspaces/{ws}").json()["slug"]
print(f"Page publique : https://{slug_ws}.pages.{domaine}/fr/{slug_page}")
