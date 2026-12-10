"""M7 — Créer les 4 agents « Frais » sur lesquels on posera les droits (copie de la chaîne de M6).

    python M7/creer_agents.py
    python M7/droits.py          # ensuite : qui peut utiliser, qui peut gérer chaque agent

Mêmes agents qu'en M6, mais propres à M7 : le module ne dépend d'aucun autre.

Les sous-agents d'abord : l'orchestrateur les désigne par leur id.
Seul l'orchestrateur est publié : les sous-agents ne sont appelés qu'à travers lui.
"""
import os

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

theme = "Droits d'accès"   # thème du module : son filtre dans l'Explorer de Secure Chat

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

# ---------------------------------------------------------------- Les 3 sous-agents
# outil = nom sous lequel l'orchestrateur voit le sous-agent (c'est ce nom que cite son prompt)
sous_agents = [
    {
        "outil": "frais_extracteur",
        "name": "M7_Frais - Extracteur_code",
        "description": "Lit un justificatif de dépense (ticket, facture) et en extrait les informations clés.",
        "temperature": 0,
        "instructions": (
            "Tu extrais les informations d'un justificatif de dépense (ticket, facture).\n\n"
            "Réponds uniquement avec ces champs :\n"
            "- date :\n- fournisseur :\n- montant TTC :\n- devise :\n"
            "- catégorie : (repas | transport | hébergement | autre)\n\n"
            "Si une information est absente, écris \"inconnu\"."
        ),
    },
    {
        "outil": "frais_controleur",
        "name": "M7_Frais - Contrôleur_code",
        "description": "Vérifie qu'une dépense respecte la politique de frais de l'entreprise.",
        "temperature": 0,
        "instructions": (
            "Tu contrôles une dépense par rapport à la politique de frais.\n\n"
            "Politique :\n"
            "- repas : 25 € max par personne\n"
            "- plusieurs couverts sans nom des invités → à vérifier\n"
            "- hébergement : 120 € max par nuit\n"
            "- transport : train 2nde classe ou taxi justifié\n"
            "- toute dépense doit avoir une date et un fournisseur\n\n"
            "Réponds avec :\n"
            "- décision : conforme | non conforme | à vérifier\n"
            "- motif : une phrase"
        ),
    },
    {
        "outil": "frais_redacteur",
        "name": "M7_Frais - Rédacteur_code",
        "description": "Rédige la réponse au salarié à partir de la décision de contrôle.",
        "temperature": 0.3,
        "instructions": (
            "Tu rédiges un court message au salarié qui a soumis une note de frais.\n\n"
            "À partir de la dépense et de la décision de contrôle :\n"
            "- annonce la décision (acceptée, refusée ou en attente de vérification),\n"
            "- rappelle le montant et la date,\n"
            "- explique le motif en une phrase,\n"
            "- reste cordial et bref (5 lignes max)."
        ),
    },
]

liens = []      # ce que l'orchestrateur recevra : un sous-agent = {agent_id, name (outil), description}
for s in sous_agents:
    agent = next((a for a in client.agents.list() if a["name"] == s["name"]), None)
    if agent is None:
        # Create an agent : un sous-agent simple, en Haiku
        agent = client.agents.create(
            name=s["name"],
            description=s["description"],
            profile="simple",
            model="claude-haiku-5-5",
            temperature=s["temperature"],
            instructions=s["instructions"],
        )
        print("Sous-agent créé :", s["name"])
    else:
        print("Sous-agent déjà existant :", s["name"])
    client.agents.update(agent["id"], category=theme, tags=[theme])     # thème du module (Explorer)
    liens.append({"agent_id": agent["id"], "name": s["outil"], "description": s["description"]})

# ---------------------------------------------------------------- L'orchestrateur
nom = "M7_Frais - Orchestrateur_code"
orchestrateur = next((a for a in client.agents.list() if a["name"] == nom), None)

if orchestrateur is None:
    # Create an agent : profil orchestrator (il peut déléguer), en Sonnet (c'est lui qui raisonne)
    orchestrateur = client.agents.create(
        name=nom,
        description="Traite une note de frais de bout en bout en déléguant aux agents spécialisés.",
        profile="orchestrator",
        model="claude-sonnet-5-5",
        temperature=0,
        instructions=(
            "Tu traites les notes de frais des salariés en déléguant à tes agents spécialisés.\n\n"
            "Pour chaque justificatif reçu, suis toujours ces étapes dans l'ordre :\n"
            "1. Envoie le justificatif à frais_extracteur pour obtenir date, fournisseur, montant et catégorie.\n"
            "2. Envoie ces informations à frais_controleur pour obtenir la décision et son motif.\n"
            "3. Envoie la dépense et la décision à frais_redacteur pour obtenir le message au salarié.\n\n"
            "Ne fais pas le travail des agents toi-même.\n"
            "Réponds à la fin avec le message du rédacteur, précédé d'un récapitulatif d'une ligne :\n"
            "montant – catégorie – décision."
        ),
        sub_agents=liens,
    )
    print("Orchestrateur créé :", nom)
else:
    print("Orchestrateur déjà existant :", nom)

# Thème : étiquette sur la carte (category) et filtre au-dessus de la grille (tags) dans l'Explorer de Secure Chat
client.agents.update(orchestrateur["id"], category=theme, tags=[theme])

# Publish : l'orchestrateur seul
client.agents.publish(orchestrateur["id"])
print("Orchestrateur publié")
