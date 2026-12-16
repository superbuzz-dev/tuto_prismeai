"""M15 — Créer l'agent « M15_Consultation base équipe_code » : il interroge la base M15 en LECTURE SEULE.

    python M15/creer_agent_lecture.py   # après creer_base.py (la base doit exister)

Lecture seule = un seul outil, file_search. Sans outil d'écriture, l'agent ne peut rien verser dans la base, quoi
que dise l'utilisateur : la limite vient des outils, pas seulement du prompt. C'est l'agent à donner aux
utilisateurs qui doivent consulter les documents sans pouvoir en ajouter (l'agent rédacteur reste réservé aux
rédacteurs, par ses droits d'accès : voir M7).
"""
import os

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
ici = os.path.dirname(__file__)
theme = "Base de connaissances"   # thème du module : son filtre dans l'Explorer de Secure Chat
nom = "M15_Consultation base équipe_code"

base = next((b for b in client.knowledge_bases.list() if b["name"] == "M15_rag_redaction_code"), None)
if base is None:
    raise SystemExit("Base M15_rag_redaction_code introuvable : lancer d'abord python M15/creer_base.py")
instructions = open(os.path.join(ici, "lecture.md"), encoding="utf-8").read()

agent = next((a for a in client.agents.list() if a["name"] == nom), None)
if agent is None:
    agent = client.agents.create(
        name=nom,
        description="Répond à vos questions à partir des documents internes de l'équipe (consultation seule).",
        profile="simple",
        model="claude-haiku-5-5",
        temperature=0,
        instructions=instructions,
    )
    print("Agent créé :", nom)
else:
    client.agents.update(agent["id"], instructions=instructions)
    print("Agent mis à jour :", nom)

# Un seul outil : la recherche dans la base (aucun outil function / mcp d'écriture)
if not any(t.get("name") == "base_equipe" for t in client.tools.list(agent["id"])):
    client.tools.create(
        agent["id"],
        name="base_equipe",
        type="file_search",
        description="Documents internes de l'équipe : fiches pratiques, procédures, comptes rendus, notes",
        vector_store_id=base["id"],
        max_num_results=5,
    )
    print("  outil ajouté : base_equipe")

client.agents.update(
    agent["id"],
    starters=[
        {"icon": "🔎", "label": "Que contient la base ?", "prompt": "Quels documents contient la base de l'équipe ?"},
        {"icon": "❓", "label": "Poser une question", "prompt": "Comment réserver une salle de réunion ?"},
    ],
    category=theme,
    tags=[theme],
)
client.agents.publish(agent["id"])
print("Agent publié :", agent["id"])
print("Outils :", [t.get("name") for t in client.tools.list(agent["id"])])
