"""M15 — Créer l'agent « M15_Rédacteur de documents_code » qui rédige un document avec l'utilisateur
puis, sur sa demande ET après son accord, le verse dans la base de connaissances (RAG).

    python M15/creer_base.py        # 1. la base (vide)
    python M15/creer_webhook.py     # 2. le webhook qui verse un texte dans la base
    python M15/creer_agent.py       # 3. l'agent (et après chaque modification de instructions.md)
    python M15/tester.py            # 4. le scénario complet

Deux outils :
  - integrer_document (type function) : POST du texte vers le webhook M15_integrer_document_code ;
    le modèle remplit les arguments {titre, contenu} d'après le schéma JSON « parameters ».
    Politique always_ask : la plateforme suspend l'appel et attend l'accord de l'utilisateur.
  - base_equipe (type file_search) : la même base, en lecture (doublons, questions).
"""
import os

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
api = os.environ["PRISMEAI_API_URL"].rstrip("/")
ws = os.environ["WORKSPACE_ID"]
ici = os.path.dirname(__file__)
theme = "Base de connaissances"   # thème du module : son filtre dans l'Explorer de Secure Chat
nom = "M15_Rédacteur de documents_code"

base = next((b for b in client.knowledge_bases.list() if b["name"] == "M15_rag_redaction_code"), None)
if base is None:
    raise SystemExit("Base M15_rag_redaction_code introuvable : lancer d'abord python M15/creer_base.py")
instructions = open(os.path.join(ici, "instructions.md"), encoding="utf-8").read()

agent = next((a for a in client.agents.list() if a["name"] == nom), None)
if agent is None:
    agent = client.agents.create(
        name=nom,
        description="Rédige avec vous un document interne (fiche, procédure, compte rendu) "
                    "puis le verse dans la base de connaissances de l'équipe, après votre accord.",
        profile="simple",
        model="claude-haiku-5-5",   # rapide : l'agent réécrit tout le document dans l'appel d'outil (limite des 30 s)
        temperature=0.3,
        instructions=instructions,
    )
    print("Agent créé :", nom)
else:
    client.agents.update(agent["id"], instructions=instructions)
    print("Agent mis à jour :", nom)

outils = {t.get("name") for t in client.tools.list(agent["id"])}
# Pas de tools.update dans le SDK : pour changer un outil, on le supprime et le script le recrée.
#   client.tools.delete(agent["id"], <id de l'outil>)
if "integrer_document" not in outils:
    client.tools.create(
        agent["id"],
        name="integrer_document",
        type="function",
        description="Verse un document terminé dans la base de connaissances de l'équipe (RAG). "
                    "À n'appeler que sur demande explicite de l'utilisateur.",
        url=f"{api}/workspaces/{ws}/webhooks/M15_integrer_document_code",
        parameters={
            "type": "object",
            "properties": {
                "titre": {"type": "string", "description": "Titre court du document, sans #"},
                "fichier": {"type": "string", "pattern": "^[a-z0-9-]+$",
                            "description": "Nom de fichier : minuscules sans accents, mots séparés par des tirets, "
                                           "sans extension (ex. reserver-salle-calanques)"},
                "contenu": {"type": "string", "description": "Document complet en markdown, dernière version validée"},
            },
            "required": ["titre", "fichier", "contenu"],
        },
    )
    print("  outil ajouté : integrer_document")
if "base_equipe" not in outils:
    client.tools.create(
        agent["id"],
        name="base_equipe",
        type="file_search",
        description="Documents internes déjà versés dans la base de l'équipe",
        vector_store_id=base["id"],
        max_num_results=5,
    )
    print("  outil ajouté : base_equipe")

# create ignore tool_permissions → update. always_ask marche aussi en profil simple (vérifié en M5/M6).
client.agents.update(
    agent["id"],
    tool_permissions={"default": "auto", "tools": [{"tool": "integrer_document", "policy": "always_ask"}]},
    starters=[
        {"icon": "📝", "label": "Rédiger une fiche pratique", "prompt": "Aide-moi à rédiger une fiche pratique."},
        {"icon": "🗒️", "label": "Mettre au propre un compte rendu", "prompt": "Je vais te coller mes notes de réunion : mets-les au propre en compte rendu."},
        {"icon": "🔎", "label": "Que contient la base ?", "prompt": "Quels documents sont déjà dans la base de l'équipe ?"},
    ],
    category=theme,
    tags=[theme],
)
client.agents.publish(agent["id"])
print("Agent publié :", agent["id"])
