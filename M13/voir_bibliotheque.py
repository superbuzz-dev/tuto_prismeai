"""M13 — Voir le contenu de la bibliothèque de prompts de l'agent M13, tel qu'il est sur la plateforme.

    python M13/voir_bibliotheque.py                  # la liste des prompts
    python M13/voir_bibliotheque.py revue-code       # un prompt en entier (variables, prompt, consignes d'usage)

La bibliothèque n'est pas une Collection : elle est dans la Prompt Library (workspace système prompt-library),
rangée par agent, sans écran dans la console. On la lit par son API REST.
"""
import os
import sys

import httpx
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
http = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"].rstrip("/") + "/workspaces/slug:prompt-library/webhooks/v1",
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=30,
)
agent = next(a for a in client.agents.list() if a["name"] == "M13_Atelier de prompts_code")


def texte(valeur):
    """Les textes sont rangés par langue ({"fr": …}) : on prend le français, sinon la première langue."""
    if isinstance(valeur, dict):
        return valeur.get("fr") or next(iter(valeur.values()), "")
    return valeur or ""


if len(sys.argv) == 1:
    # La liste
    prompts = http.get("/prompts", params={"agent_id": agent["id"]}).json()["prompts"]
    print(f"{len(prompts)} prompt(s) dans la bibliothèque de {agent['name']} ({agent['id']})\n")
    for p in sorted(prompts, key=lambda p: (p["category"], p["name"])):
        print(f"  {p['category']:<11} {p['name']:<32} {texte(p['title'])}")
    print("\nPour en voir un : python M13/voir_bibliotheque.py <name>")
else:
    # Un prompt en entier
    r = http.get(f"/prompts/{sys.argv[1]}", params={"agent_id": agent["id"]})
    if r.status_code == 404:
        sys.exit(f"Pas de prompt « {sys.argv[1]} » dans la bibliothèque.")
    r.raise_for_status()
    p = r.json()
    print(f"# {texte(p['title'])}   ({p['name']}, catégorie {p['category']}, tags {p.get('tags', [])})\n")
    print("Variables :")
    for arg in p.get("arguments", []):
        obligatoire = "obligatoire" if arg.get("required") else "facultative"
        print(f"  {{{{{arg['name']}}}}} ({obligatoire}) : {arg.get('description', '')}")
    # La description contient aussi les consignes d'usage (ajoutées par publier_bibliotheque.py)
    print(f"\n{texte(p['description'])}\n")
    print("—— Prompt ——\n")
    print(texte(p["content"]))
