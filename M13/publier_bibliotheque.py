"""M13 — Publier les fiches de M13/bibliotheque/*.md dans la Prompt Library de l'agent M13.

    python M13/publier_bibliotheque.py

Une fiche = un fichier .md : en-tête YAML (name, title, description, category, tags, arguments),
puis une section « ## Prompt » et une section « ## Consignes d'usage ».
Les fichiers sont la référence : le script crée les prompts absents et met à jour les autres.
Il signale (sans les supprimer) les prompts présents sur la plateforme mais plus dans le dossier.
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
# La Prompt Library n'est pas dans le SDK : on appelle son API REST (webhooks du workspace prompt-library)
http = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"].rstrip("/") + "/workspaces/slug:prompt-library/webhooks/v1",
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=30,
)

# La bibliothèque est rangée PAR AGENT : il faut l'id de l'agent M13
agent = next(a for a in client.agents.list() if a["name"] == "M13_Atelier de prompts_code")
agent_id = agent["id"]


def lire_fiche(chemin):
    """Découpe un fichier .md en : en-tête YAML, texte du prompt, consignes d'usage."""
    _, entete, corps = chemin.read_text(encoding="utf-8").split("---\n", 2)
    fiche = yaml.safe_load(entete)
    prompt, consignes = corps.split("## Consignes d'usage")
    fiche["prompt"] = prompt.replace("## Prompt", "").strip()
    fiche["consignes"] = consignes.strip()
    return fiche


existants = {p["name"] for p in http.get("/prompts", params={"agent_id": agent_id}).json()["prompts"]}
publies = set()

for chemin in sorted((Path(__file__).parent / "bibliotheque").glob("*.md")):
    fiche = lire_fiche(chemin)
    corps = {
        "agent_id": agent_id,
        "name": fiche["name"],
        "category": fiche["category"],
        "tags": fiche.get("tags", []),
        "arguments": fiche.get("arguments", []),
        # Textes par langue ({"fr": …}) ; sans langue, la plateforme les range en « en »
        "title": {"fr": fiche["title"]},
        # Pas de champ « consignes d'usage » dans la Prompt Library (un champ inconnu est ignoré) :
        # on les ajoute à la description, que l'agent voit en listant la bibliothèque
        "description": {"fr": f"{fiche['description']}\n\nConsignes d'usage :\n{fiche['consignes']}"},
        "content": {"fr": fiche["prompt"]},
    }
    if fiche["name"] in existants:
        r = http.patch(f"/prompts/{fiche['name']}", params={"agent_id": agent_id}, json=corps)
        action = "mis à jour"
    else:
        r = http.post("/prompts", json=corps)
        action = "créé     "
    r.raise_for_status()
    publies.add(fiche["name"])
    print(f"{action}  {fiche['name']:<22} ({fiche['category']})")

for nom in sorted(existants - publies):
    print(f"absent du dossier : {nom}  (supprimer : DELETE /prompts/{nom}?agent_id=…)")

print(f"\n{len(publies)} prompt(s) dans la bibliothèque de l'agent {agent_id}")
