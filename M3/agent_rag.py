"""M3 — Créer un agent simple relié à la base M3_rag_vdm_code, le publier, lui poser une question.

    python M3/creer_base.py   # d'abord : la base
    python M3/agent_rag.py

Même chose qu'en M2, plus un outil : file_search, la recherche dans la base de connaissances.
"""
import os

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

theme = "Démarches"   # thème du module : son filtre dans l'Explorer de Secure Chat

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

nom = "M3_Démarches usagers_code"
base = next(b for b in client.knowledge_bases.list() if b["name"] == "M3_rag_vdm_code")

# Déjà là ? On ne crée pas de doublon.
agent = next((a for a in client.agents.list() if a["name"] == nom), None)

if agent is None:
    # Create an agent
    agent = client.agents.create(
        name=nom,
        description="Répond aux habitants sur les démarches de la Ville de Marseille",
        profile="simple",
        model="claude-haiku-5-5",
        instructions=(
            "Tu es l'assistant des démarches de la Ville de Marseille.\n"
            "Cherche toujours dans les documents (outil demarches_marseille) avant de répondre.\n"
            "N'utilise que les informations retrouvées, et termine par le nom du document utilisé.\n"
            "Si l'information n'y est pas, réponds : « Je ne trouve pas cette information "
            "dans les documents de la Ville. »"
        ),
    )

    # Add a tool : la recherche dans la base (file_search)
    client.tools.create(
        agent["id"],
        type="file_search",
        name="demarches_marseille",
        description="Documents officiels de la Ville de Marseille : identité, état civil, élections, "
                    "école, cantine, périscolaire, subventions aux associations, Pause Fraîcheur.",
        vector_store_id=base["id"],
        max_num_results=5,
    )
    print("Agent créé :", agent["id"])
else:
    print("Agent déjà existant :", agent["id"])

# Thème : étiquette sur la carte (category) et filtre au-dessus de la grille (tags) dans l'Explorer de Secure Chat
client.agents.update(agent["id"], category=theme, tags=[theme])

# Publish
client.agents.publish(agent["id"])

# Send a message
reponse = client.agents.messages.send(
    agent["id"],
    message={"parts": [{"text": "Comment inscrire mon enfant à la cantine ?"}]},
)
print(reponse["task"]["output"]["messages"][-1]["parts"][0]["text"])
