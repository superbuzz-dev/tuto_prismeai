"""M12 — Pousser la page « Analyse financière » et son automatisation dans le workspace.

    python M11/creer_agent.py        # d'abord (si pas déjà fait) : l'agent de M11
    python M11/creer_webhook.py      # puis le webhook de M11
    python M12/deployer.py           # puis, après chaque modification de M12/app/*.yml

M12 réutilise l'agent et le webhook de M11 sans les toucher : la page émet un événement, l'automatisation
M12_analyser_code lit les deux fichiers déposés et appelle l'automatisation M11_comparer_code par son slug.
Pas de nouvelle clé API : c'est M11_comparer_code qui s'authentifie auprès de l'agent.
Le SDK couvre les agents, pas les automatisations ni les pages : on passe par l'API REST (httpx).
"""
import os
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv

load_dotenv()

http = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=60,
)
ws = os.environ["WORKSPACE_ID"]
dossier = Path(__file__).parent / "app"
webhook_m11 = "M11_comparer_code"
slug_automatisation = "M12_analyser_code"
slug_page = "M12_analyse_financiere_code"

if http.get(f"/workspaces/{ws}/automations/{webhook_m11}").status_code != 200:
    raise SystemExit(f"Automatisation {webhook_m11} introuvable : lancer d'abord M11/creer_agent.py et M11/creer_webhook.py")


def lire(fichier, remplacements):
    """Lit un YAML de M12/app/ en remplaçant les mots en MAJUSCULES (SLUG, NOM…)."""
    texte = (dossier / fichier).read_text(encoding="utf-8")
    for cle, valeur in remplacements.items():
        texte = texte.replace(cle, valeur)
    return yaml.safe_load(texte)


def pousser(genre, slug, contenu):
    """Crée ou met à jour une automatisation ou une page (genre = "automations" ou "pages")."""
    if http.get(f"/workspaces/{ws}/{genre}/{slug}").status_code == 200:
        r = http.patch(f"/workspaces/{ws}/{genre}/{slug}", json=contenu)
        print(f"{genre} mis à jour : {slug}")
    else:
        r = http.post(f"/workspaces/{ws}/{genre}", json=contenu)
        print(f"{genre} créé : {slug}")
    r.raise_for_status()
    return r.json()


# 1. L'automatisation (événement analyse-demandee → M11_comparer_code → événement analyse-prete)
pousser("automations", slug_automatisation, lire("analyser.yml", {
    "SLUG": slug_automatisation, "NOM": "M12_Analyser depuis la page_code", "WEBHOOK_M11": webhook_m11,
}))

# 2. La page, rendue publique (le partage se règle sur l'id de la page, pas son slug)
page = pousser("pages", slug_page, lire("page.yml", {"SLUG": slug_page, "NOM": "M12_Analyse financière_code"}))
http.post(f"/pages/{page['id']}/permissions", json={
    "target": {"public": True},
    "permissions": {"policies": {"read": True}},
}).raise_for_status()

# URL : https://<slug du workspace>.pages.<domaine de l'instance>/fr/<slug de la page>
domaine = httpx.URL(os.environ["PRISMEAI_API_URL"]).host.removeprefix("api.")
slug_ws = http.get(f"/workspaces/{ws}").json()["slug"]
print(f"Page publique : https://{slug_ws}.pages.{domaine}/fr/{slug_page}")
