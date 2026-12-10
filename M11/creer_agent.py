"""M11 — Créer l'agent d'analyse financière « M11_Analyste financier_code » et le publier.

    python M11/creer_agent.py
    python M11/creer_webhook.py       # ensuite : l'automatisation (webhook)
    streamlit run M11/app.py          # enfin : la page

Pas d'outil ni de base : les deux documents arrivent dans le message. Le prompt est dans instructions.md.
Relancer le script après avoir modifié instructions.md met l'agent à jour.
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

theme = "Finance"   # thème du module : son filtre dans l'Explorer de Secure Chat

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

nom = "M11_Analyste financier_code"
instructions = (Path(__file__).parent / "instructions.md").read_text(encoding="utf-8")
agent = next((a for a in client.agents.list() if a["name"] == nom), None)

if agent is None:
    agent = client.agents.create(
        name=nom,
        description="Compare deux documents financiers et rédige une analyse comparative",
        profile="simple",
        model="claude-haiku-5-5",            # rapide : l'appel du webhook est coupé à 30 s,
        temperature=0,
        instructions=instructions,
    )
    print("Agent créé :", agent["id"])
else:
    client.agents.update(agent["id"], model="claude-haiku-5-5", instructions=instructions)
    print("Agent mis à jour :", agent["id"])

# Thème : étiquette sur la carte (category) et filtre au-dessus de la grille (tags) dans l'Explorer de Secure Chat
client.agents.update(agent["id"], category=theme, tags=[theme])

# Publish : obligatoire pour être appelé depuis une automatisation
client.agents.publish(agent["id"])
print("Agent publié")
