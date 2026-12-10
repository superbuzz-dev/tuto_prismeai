"""M2 — Créer (ou mettre à jour) par le SDK l'agent « M2_Support Prisme.ai_code », puis le publier.

    python M2/creer_agent.py
    python M2/question_agent.py     # ensuite : lui poser des questions

Agent simple : pas de base de connaissances, seulement des instructions (M2/instructions.md),
qui listent les pages de docs.prisme.ai à citer. Le RAG, c'est M3.
Le script écrit AGENT_ID dans le .env, comme on le copierait depuis l'URL de l'agent dans la console.
"""
import os
from pathlib import Path

from dotenv import load_dotenv, set_key
from prismeai import PrismeAI

load_dotenv()

theme = "Support Prisme.ai"   # thème du module : son filtre dans l'Explorer de Secure Chat

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

nom = "M2_Support Prisme.ai_code"
reglages = dict(
    name=nom,
    description="Expert Prisme.ai : répond aux questions fréquentes et renvoie vers la documentation officielle",
    profile="simple",                 # type « Répondeur » dans la console
    model="claude-haiku-5-5",
    temperature=0,                    # 0 = réponses stables (voir README « La température »)
    category=theme,                   # étiquette sur la carte de l'agent dans l'Explorer de Secure Chat
    tags=[theme],                     # filtre au-dessus de la grille de l'Explorer
    instructions=(Path(__file__).parent / "instructions.md").read_text(encoding="utf-8"),
)

agent = next((a for a in client.agents.list() if a["name"] == nom), None)
if agent is None:
    # Create an agent : seulement des instructions, aucun outil
    agent = client.agents.create(**reglages)
    print("Agent créé :", agent["id"])
else:
    agent = client.agents.update(agent["id"], **reglages)
    print("Agent mis à jour :", agent["id"])

# Pas de base de connaissances : on retire celle d'une version précédente du script
for outil in client.tools.list(agent["id"]):
    if outil.get("type") == "file_search" and "id" in outil:
        client.tools.delete(agent["id"], outil["id"])
        print("  outil retiré :", outil["name"])

# Publish : obligatoire pour lui envoyer des messages
client.agents.publish(agent["id"])
set_key(".env", "AGENT_ID", agent["id"])
print("Agent publié ; AGENT_ID écrit dans .env")
