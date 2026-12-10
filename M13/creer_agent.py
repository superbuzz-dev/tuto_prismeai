"""M13 — Créer l'agent « M13_Atelier de prompts_code », relié à SA bibliothèque de prompts, et le publier.

    python M13/creer_agent.py
    python M13/publier_bibliotheque.py     # ensuite : remplir la bibliothèque
    python M13/atelier.py                  # enfin : dialoguer avec l'agent

La Prompt Library de Prisme.ai range les prompts PAR AGENT (agent_id obligatoire).
L'agent la consulte par son serveur MCP (outil prompt_library). Le prompt de l'agent est dans instructions.md :
relancer le script après l'avoir modifié met l'agent à jour.
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

theme = "Prompts"   # thème du module : son filtre dans l'Explorer de Secure Chat

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

nom = "M13_Atelier de prompts_code"
instructions = (Path(__file__).parent / "instructions.md").read_text(encoding="utf-8")
agent = next((a for a in client.agents.list() if a["name"] == nom), None)

if agent is None:
    agent = client.agents.create(
        name=nom,
        description="Aide à transformer une intention en prompt clair et réutilisable ; consulte la bibliothèque de prompts",
        profile="simple",
        model="claude-haiku-5-5",            # rapide : tout appel à un agent est coupé à 30 s
        temperature=0.3,                     # un peu de souplesse pour rédiger, sans fantaisie
        instructions=instructions,
    )
    print("Agent créé :", agent["id"])
else:
    client.agents.update(agent["id"], instructions=instructions)
    print("Agent mis à jour :", agent["id"])

# L'outil : le serveur MCP de la Prompt Library, limité à la bibliothèque de CET agent (?agent_id=)
# (le modèle ne connaît pas son propre id : on le met dans l'URL)
serveur = (f"{os.environ['PRISMEAI_API_URL'].rstrip('/')}"
           f"/workspaces/slug:prompt-library/webhooks/mcp?agent_id={agent['id']}")
if not any(t.get("name") == "bibliotheque" for t in client.tools.list(agent["id"])):
    client.tools.create(
        agent["id"],
        type="mcp",
        name="bibliotheque",                 # l'outil vu par le modèle : bibliotheque__prompt_library
        description="Bibliothèque de prompts réutilisables : recherche par mots-clés, catégorie ou nom exact.",
        server=serveur,
    )
    print("Outil bibliothèque ajouté")

# Thème : étiquette sur la carte (category) et filtre au-dessus de la grille (tags) dans l'Explorer de Secure Chat
client.agents.update(agent["id"], category=theme, tags=[theme])

# Publish : obligatoire pour lui envoyer des messages
client.agents.publish(agent["id"])
print("Agent publié")
