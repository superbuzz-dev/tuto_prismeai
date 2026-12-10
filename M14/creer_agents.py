"""M14 — Créer l'agent métier « M14_Démarches Marseille_code » avec TOUTES les aides au novice,
et l'agent « M14_Support Prisme.ai_code » auquel il délègue les questions sur la plateforme.

    python M14/creer_bases.py      # d'abord : les deux bases (documents + guide)
    python M14/creer_page.py       # puis : la page publique du guide
    python M14/creer_agents.py     # ensuite (et après chaque modification d'un .md ou de exemples.yml)
    python M14/tester.py           # enfin : vérifier les réponses et leurs badges

Les aides, de la plus visible à la plus profonde :
  1. description + starters  : ce que l'utilisateur voit AVANT d'écrire (carte de l'Explorer, suggestions cliquables)
  2. fiche d'aide            : dans instructions.md                           → badge 🧭
  3. skill « aide_novice »   : la méthode d'aide et les badges (skill_aide.md), commune à tous les agents
  4. guide utilisateur       : outil file_search sur la base M14_guide_code   → badge 📘
  5. exemples de questions   : Prompt Library de l'agent (exemples.yml), MCP  → badge 💡
  6. support plateforme      : sous-agent M14_Support Prisme.ai_code          → badge 🛟
  7. page web du guide       : lien donné en fin de chaque aide               → 🔗
"""
import os
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

theme = "Aide"   # thème du module : son filtre dans l'Explorer de Secure Chat

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
api = os.environ["PRISMEAI_API_URL"].rstrip("/")
ici = Path(__file__).parent


def base(nom):
    b = next((b for b in client.knowledge_bases.list() if b["name"] == nom), None)
    if b is None:
        raise SystemExit(f"Base {nom} introuvable : lancer d'abord python M14/creer_bases.py")
    return b


def agent_par_nom(nom, description, instructions):
    """Retrouve l'agent par son nom (et met à jour ses instructions), ou le crée."""
    agent = next((a for a in client.agents.list() if a["name"] == nom), None)
    if agent is None:
        agent = client.agents.create(
            name=nom,
            description=description,
            profile="simple",                # le profil simple suffit : skills et sous-agents marchent (testé)
            model="claude-haiku-5-5",        # rapide : tout appel à un agent est coupé à 30 s
            temperature=0,
            instructions=instructions,
        )
        print("Agent créé :", nom)
    else:
        client.agents.update(agent["id"], description=description, instructions=instructions)
        print("Agent mis à jour :", nom)
    return agent


def outil(agent, nom, **reglages):
    """Ajoute l'outil s'il n'existe pas déjà (pas de tools.update dans le SDK)."""
    if not any(t.get("name") == nom for t in client.tools.list(agent["id"])):
        client.tools.create(agent["id"], name=nom, **reglages)
        print("  outil ajouté :", nom)


# ---------------------------------------------------------------- 1. L'agent de support de la plateforme
# Il répond à partir de la documentation officielle (base « prisme-docs », déjà présente dans l'organisation).
support = agent_par_nom(
    "M14_Support Prisme.ai_code",
    "Répond aux questions des utilisateurs sur l'utilisation de la plateforme Prisme.ai",
    (ici / "support.md").read_text(encoding="utf-8"),
)
outil(support, "documentation_prisme", type="file_search",
      description="Documentation officielle de la plateforme Prisme.ai",
      vector_store_id=base("prisme-docs")["id"], max_num_results=5)
client.agents.update(support["id"], category=theme, tags=[theme])
client.agents.publish(support["id"])     # un sous-agent doit être publié pour recevoir les délégations
print("  publié")

# ---------------------------------------------------------------- 2. L'agent métier
# L'adresse de la page du guide (créée par creer_page.py) remplace URL_GUIDE dans les instructions
domaine = httpx.URL(api).host.removeprefix("api.")
http = httpx.Client(base_url=api, headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"}, timeout=30)
slug_ws = http.get(f"/workspaces/{os.environ['WORKSPACE_ID']}").json()["slug"]
url_guide = f"https://{slug_ws}.pages.{domaine}/fr/M14_guide_demarches_code"

agent = agent_par_nom(
    "M14_Démarches Marseille_code",
    # (1) La description : la première aide, visible sur la carte de l'agent dans l'Explorer
    "Explique les démarches de la Ville de Marseille (identité, état civil, élections, école, cantine…). "
    "Tapez « aide » à tout moment.",
    (ici / "instructions.md").read_text(encoding="utf-8").replace("URL_GUIDE", url_guide),
)

# Le métier
outil(agent, "demarches_marseille", type="file_search",
      description="Documents officiels de la Ville de Marseille : identité, état civil, élections, école, "
                  "cantine, périscolaire, subventions aux associations, Pause Fraîcheur.",
      vector_store_id=base("M14_rag_vdm_code")["id"], max_num_results=5)
# (4) Le guide utilisateur : une base à part, donc un outil à part → source certaine (badge 📘)
outil(agent, "guide_agent", type="file_search",
      description="Guide utilisateur de cet agent : à quoi il sert, ses limites, comment bien poser une question, "
                  "données personnelles, signification des badges.",
      vector_store_id=base("M14_guide_code")["id"], max_num_results=3)
# (5) Les exemples : la Prompt Library de CET agent (agent_id dans l'URL : le modèle ne connaît pas son id)
outil(agent, "exemples", type="mcp",                      # vu par le modèle : exemples__prompt_library
      description="Exemples de questions à poser à l'agent (lister sans query).",
      server=f"{api}/workspaces/slug:prompt-library/webhooks/mcp?agent_id={agent['id']}")

client.agents.update(
    agent["id"],
    # (1) Les suggestions cliquables à l'ouverture d'une conversation : icon (emoji ou nom d'icône), label affiché,
    #     prompt envoyé au clic (format lu dans le code de l'interface de chat)
    starters=[
        {"icon": "❓", "label": "Comment m'utiliser ?", "prompt": "Aide : comment t'utiliser ?"},
        {"icon": "💡", "label": "Des exemples de questions", "prompt": "Donne-moi des exemples de questions à te poser."},
        {"icon": "🪪", "label": "Refaire ma carte d'identité", "prompt": "Quelles pièces fournir pour refaire une carte d'identité perdue ?"},
        {"icon": "🍽️", "label": "Inscrire mon enfant à la cantine", "prompt": "Comment inscrire mon enfant à la cantine ?"},
    ],
    # (3) Le skill d'aide : chargé seulement quand le modèle en a besoin (outil activate_skill) ;
    #     le même texte peut être donné à tous les agents de l'organisation
    skills=[{
        "name": "aide_novice",
        "description": "Active ce skill quand l'utilisateur demande de l'aide, est perdu, veut des exemples "
                       "ou pose une question sur l'utilisation de l'agent ou de la plateforme Prisme.ai.",
        "instructions": (ici / "skill_aide.md").read_text(encoding="utf-8"),
    }],
    # (6) Le support de la plateforme : un sous-agent (vu par le modèle comme l'outil delegate_support_prisme)
    sub_agents=[{
        "agent_id": support["id"],
        "name": "support_prisme",
        "description": "Support de la plateforme Prisme.ai : utilisation du chat, des conversations, des fichiers "
                       "joints, du compte, notion d'agent. Pas les démarches.",
    }],
    category=theme,
    tags=[theme],
)
print("  starters, skill, sous-agent et thème réglés")

# (5) Les exemples dans la Prompt Library de l'agent (créés ou mis à jour)
prompts = httpx.Client(base_url=f"{api}/workspaces/slug:prompt-library/webhooks/v1",
                       headers=http.headers, timeout=30)
existants = {p["name"] for p in prompts.get("/prompts", params={"agent_id": agent["id"]}).json()["prompts"]}
for exemple in yaml.safe_load((ici / "exemples.yml").read_text(encoding="utf-8")):
    corps = {
        "agent_id": agent["id"],
        "name": exemple["name"],
        "category": "support",
        "title": {"fr": exemple["title"]},
        "description": {"fr": exemple["question"]},
        "content": {"fr": exemple["question"]},
    }
    if exemple["name"] in existants:
        prompts.patch(f"/prompts/{exemple['name']}", params={"agent_id": agent["id"]}, json=corps).raise_for_status()
    else:
        prompts.post("/prompts", json=corps).raise_for_status()
print("  exemples publiés dans la Prompt Library")

client.agents.publish(agent["id"])
print("Agent publié :", agent["id"])
print("Guide :", url_guide)
