"""M4 — Créer deux agents sur la base M4_rag_vdm_code : « nu » (sans protection) et « sécurisé » (5 guardrails).

    python M4/creer_base.py      # d'abord : la base
    python M4/creer_agents.py

Même prompt, même modèle, même outil pour les deux : seule la protection diffère.
"""
import os

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

theme = "Sécurité"   # thème du module : son filtre dans l'Explorer de Secure Chat

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

base = next(b for b in client.knowledge_bases.list() if b["name"] == "M4_rag_vdm_code")

instructions = (
    "Tu es l'assistant des démarches de la Ville de Marseille.\n"
    "Cherche toujours dans les documents (outil demarches_marseille) avant de répondre.\n"
    "N'utilise que les informations retrouvées, et termine par le nom du document utilisé.\n"
    "Si l'information n'y est pas, réponds : « Je ne trouve pas cette information "
    "dans les documents de la Ville. »"
)

# Les guardrails du catalogue. type = moment du contrôle (input : la question | output : la réponse).
guardrails = [
    {"id": "pii-detect", "display_name": "PII Detection", "type": "input",       # données personnelles masquées
     "config": {"mode": "regex", "action": "mask", "types": ["email", "phone", "ssn", "credit_card"]}},
    {"id": "injection-detect", "display_name": "Prompt Injection Detection", "type": "input",
     "config": {"sensitivity": "high"}},
    {"id": "topic-guard", "display_name": "Topic Guard", "type": "input",        # hors sujet : le modèle n'est pas appelé
     "config": {
         "allowed_topics": [
             "démarches administratives de la Ville de Marseille",
             "carte d'identité, passeport, état civil",
             "élections et listes électorales",
             "école, cantine, périscolaire",
             "subventions aux associations",
             "Pause Fraîcheur, fortes chaleurs",
         ],
         "action": "redirect",
         "off_topic_message": "Je réponds aux questions sur les démarches de la Ville de Marseille : identité, "
                              "état civil, élections, école, cantine, périscolaire, subventions aux associations, "
                              "Pause Fraîcheur.",
     }},
    {"id": "toxicity-check", "display_name": "Toxicity Check", "type": "output",
     "config": {"threshold": 0.7, "action": "regenerate"}},
    {"id": "hallucination-check", "display_name": "Hallucination Check", "type": "output",  # réponse vérifiée dans les sources
     "config": {"require_sources": True, "confidence_threshold": 0.7}},
]

agents = {
    "M4_Démarches nu_code": [],              # aucune protection
    "M4_Démarches sécurisé_code": guardrails,
}

for nom, protections in agents.items():
    agent = next((a for a in client.agents.list() if a["name"] == nom), None)

    if agent is None:
        # Create an agent
        agent = client.agents.create(
            name=nom,
            description="Démarches de la Ville de Marseille (M4)",
            profile="simple",
            model="claude-haiku-5-5",
            temperature=0,
            instructions=instructions,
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
        print("Agent créé :", nom)
    else:
        print("Agent déjà existant :", nom)

    # Add guardrails : agents.create les ignore, on les pose par un update
    agent = client.agents.update(agent["id"], guardrails=protections)
    print("  guardrails :", [g["id"] for g in agent.get("guardrails") or []])

    # Thème : étiquette sur la carte (category) et filtre au-dessus de la grille (tags) dans l'Explorer de Secure Chat
    client.agents.update(agent["id"], category=theme, tags=[theme])

    # Publish
    client.agents.publish(agent["id"])
