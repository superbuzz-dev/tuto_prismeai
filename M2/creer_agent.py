"""M2 — Créer par le SDK l'agent « M2_Support Prisme.ai_code », nourri par la doc Prisme.ai et la FAQ.

    python M2/creer_agent.py
    python M2/question_agent.py     # ensuite : lui poser des questions

La ressource est la base Knowledges « prisme-docs » (doc officielle docs.prisme.ai + FAQ, 37 documents),
qui existe déjà sur l'instance Alten : on la réutilise. Le RAG en détail, c'est M3.
Le script écrit AGENT_ID dans le .env, comme on le copierait depuis l'URL de l'agent dans la console.
"""
import os

from dotenv import load_dotenv, set_key
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

base = next(b for b in client.knowledge_bases.list() if b["name"] == "prisme-docs")
nom = "M2_Support Prisme.ai_code"
agent = next((a for a in client.agents.list() if a["name"] == nom), None)

if agent is None:
    # Create an agent : profil simple (type « Répondeur » dans la console)
    agent = client.agents.create(
        name=nom,
        description="Répond aux questions sur Prisme.ai à partir de la documentation et de la FAQ",
        profile="simple",
        model="claude-haiku-5-5",
        temperature=0,
        instructions=(
            "Tu es l'agent de support de Prisme.ai. Tu réponds en français, de façon courte et claire, "
            "uniquement à partir de la documentation Prisme.ai et de la FAQ fournies.\n"
            "Si la réponse n'y figure pas, réponds : « Je ne sais pas, cette information n'est pas "
            "dans la documentation. »\n"
            "Avant chaque réponse, cherche dans l'outil knowledge_base et cite la page de documentation utilisée."
        ),
    )
    # Add a tool : la recherche dans la base prisme-docs
    client.tools.create(
        agent["id"],
        type="file_search",
        name="knowledge_base",
        description="Documentation officielle Prisme.ai (docs.prisme.ai) et FAQ.",
        vector_store_id=base["id"],
        max_num_results=5,
    )
    print("Agent créé :", agent["id"])
else:
    print("Agent déjà existant :", agent["id"])

# Publish : obligatoire pour lui envoyer des messages
client.agents.publish(agent["id"])
set_key(".env", "AGENT_ID", agent["id"])
print("Agent publié ; AGENT_ID écrit dans .env")
