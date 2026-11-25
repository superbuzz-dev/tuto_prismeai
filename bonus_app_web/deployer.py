"""Bonus — Pousser l'automatisation et la page « Démarches Marseille » dans le workspace.

    python bonus_app_web/creer_agent.py      # d'abord : la base et l'agent publié
    python bonus_app_web/deployer.py         # puis, après chaque modification de bonus_app_web/app/*.yml

1. une clé API de l'agent, rangée dans un secret du workspace (la page peut être publique : le visiteur n'a pas
   de jeton à transmettre à l'agent) ; le secret n'est donné qu'à la création de la clé : on la recrée à chaque fois ;
2. l'automatisation bonus_app_web/app/repondre.yml (événement question-posee → agent → événement reponse-prete) ;
3. la page bonus_app_web/app/page.yml, rendue publique.
Le SDK couvre les agents, pas les automatisations ni les pages : on passe par l'API REST (httpx).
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
http = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=60,
)
ws = os.environ["WORKSPACE_ID"]
dossier = Path(__file__).parent / "app"
secret = "Bonus_cle_agent_code"
slug_automatisation = "Bonus_repondre_code"
slug_page = "Bonus_demarches_code"

agent = next(a for a in client.agents.list() if a["name"] == "Bonus_Démarches_code")


def lire(fichier, remplacements):
    """Lit un YAML de bonus_app_web/app/ en remplaçant les mots en MAJUSCULES (SLUG, NOM…)."""
    texte = (dossier / fichier).read_text(encoding="utf-8")
    for cle, valeur in remplacements.items():
        texte = texte.replace(cle, valeur)
    return yaml.safe_load(texte)


# ---------------------------------------------------------------- 1. Clé API de l'agent → secret → config
cles = f"/workspaces/slug:agent-factory/webhooks/v1/agents/{agent['id']}/api-keys"
http.delete(f"{cles}/bonus-page-code")                    # l'ancienne, si elle existe
r = http.post(cles, json={
    "name": "Bonus page (code)",
    "slug": "bonus-page-code",
    "permissions": ["agents:read"],
    "expiresAt": "2027-12-31T00:00:00Z",
})
r.raise_for_status()
http.patch(f"/workspaces/{ws}/security/secrets", json={secret: {"value": r.json()["apiKey"]}}).raise_for_status()

# L'automatisation lit le secret à travers la config (PATCH /config REMPLACE tout : relire, ajouter, réécrire)
config = http.get(f"/workspaces/{ws}/config").json().get("value") or {}
config[secret] = "{{secret.%s}}" % secret
http.patch(f"/workspaces/{ws}/config", json={"value": config}).raise_for_status()
print(f"Clé API de l'agent créée, rangée dans le secret {secret}")

# ---------------------------------------------------------------- 2. L'automatisation
automatisation = lire("repondre.yml", {
    "SLUG": slug_automatisation, "NOM": "Bonus_Répondre à la page_code",
    "AGENT_ID": agent["id"], "SECRET": secret,
})
if http.get(f"/workspaces/{ws}/automations/{slug_automatisation}").status_code == 200:
    r = http.patch(f"/workspaces/{ws}/automations/{slug_automatisation}", json=automatisation)
    print("Automatisation mise à jour :", slug_automatisation)
else:
    r = http.post(f"/workspaces/{ws}/automations", json=automatisation)
    print("Automatisation créée :", slug_automatisation)
r.raise_for_status()

# ---------------------------------------------------------------- 3. La page
page = lire("page.yml", {"SLUG": slug_page, "NOM": "Bonus_Démarches Marseille_code"})
if http.get(f"/workspaces/{ws}/pages/{slug_page}").status_code == 200:
    r = http.patch(f"/workspaces/{ws}/pages/{slug_page}", json=page)
    print("Page mise à jour :", slug_page)
else:
    r = http.post(f"/workspaces/{ws}/pages", json=page)
    print("Page créée :", slug_page)
r.raise_for_status()

# Accès : page publique (lecture pour tous, sans compte). Le partage se règle sur l'id de la page, pas son slug.
# Pour une page privée (visiteur connecté) : supprimer ce partage (DELETE /pages/{id}/permissions/*).
http.post(f"/pages/{r.json()['id']}/permissions", json={
    "target": {"public": True},
    "permissions": {"policies": {"read": True}},
}).raise_for_status()

# URL : https://<slug du workspace>.pages.<domaine de l'instance>/fr/<slug de la page>
domaine = httpx.URL(os.environ["PRISMEAI_API_URL"]).host.removeprefix("api.")
slug_ws = http.get(f"/workspaces/{ws}").json()["slug"]
print(f"Page publique : https://{slug_ws}.pages.{domaine}/fr/{slug_page}")
