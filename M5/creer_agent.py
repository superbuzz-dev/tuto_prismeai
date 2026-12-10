"""M5 — Créer l'agent « M5_Équipements_code » relié au serveur MCP de la collection, écritures sous validation.

    python M5/collection.py      # d'abord : la collection
    python M5/creer_agent.py

L'agent lit librement ; chaque écriture (insert, update, upsert, delete) attend une validation humaine :
tool_permissions, politique « always_ask » sur les outils d'écriture.
Piège : le guardrail Action Approval du catalogue est accepté par l'API mais n'a pas été appliqué
sur cette instance (testé avec les profils simple et agent_full) : on utilise tool_permissions.
"""
import os

import httpx
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

theme = "Équipements"   # thème du module : son filtre dans l'Explorer de Secure Chat

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
http = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=60,
)
API = "/workspaces/slug:ai-collection-v3/webhooks/v1/collections"

nom = "M5_Équipements_code"
collection = next(c for c in http.get(API).json()["items"] if c["name"] == "M5_Équipements municipaux_code")
cid = collection["coll_id"]

# Déjà là ? On ne crée pas de doublon.
agent = next((a for a in client.agents.list() if a["name"] == nom), None)

if agent is None:
    # 1. Une clé API de la collection pour l'agent. Ses droits (read, write) = ce que l'agent pourra faire.
    #    Le secret n'est donné qu'une fois, à la création : il part directement dans l'outil de l'agent.
    r = http.post(f"{API}/{cid}/api-keys", json={
        "name": "Agent M5 (code)",
        "slug": "m5-agent-code",
        "permissions": ["read", "write"],
        "expiresAt": "2027-12-31T00:00:00Z",
    })
    r.raise_for_status()
    secret = r.json()["secret"]

    # 2. Create an agent
    agent = client.agents.create(
        name=nom,
        description="Renseigne sur les équipements municipaux de Marseille et met la liste à jour",
        profile="simple",
        model="claude-haiku-5-5",
        temperature=0,
        instructions=(
            "Tu renseignes les agents de la Ville sur les équipements municipaux de Marseille.\n"
            "- Pour toute question, interroge la collection (outils equipements__…) : "
            "ne réponds jamais de mémoire.\n"
            "- Pour ajouter ou modifier un équipement, récapitule d'abord ce que tu vas écrire, puis écris.\n"
            "- Recopie les valeurs (horaires, adresses) telles qu'elles sont dans la collection.\n"
            "- Si rien ne correspond, dis-le simplement."
        ),
    )

    # 3. Add a tool : le serveur MCP de la collection (ses outils s'appelleront equipements__data_query, …)
    client.tools.create(
        agent["id"],
        type="mcp",
        name="equipements",
        description="Collection des équipements municipaux (nom, type, arrondissement, adresse, horaires).",
        server=f"{os.environ['PRISMEAI_API_URL'].rstrip('/')}{API}/{cid}/mcp",
        headers={"Authorization": f"Bearer {secret}"},
    )
    print("Agent créé :", agent["id"])
else:
    print("Agent déjà existant :", agent["id"])

# 4. Validation humaine avant chaque écriture (agents.create ignore tool_permissions : on passe par update)
client.agents.update(agent["id"], tool_permissions={
    "default": "auto",                     # les autres outils (lecture) : sans validation
    "tools": [{"tool": f"equipements__{outil}", "policy": "always_ask"}
              for outil in ("data_insert", "data_update", "data_upsert", "data_delete")],
})

# Thème : étiquette sur la carte (category) et filtre au-dessus de la grille (tags) dans l'Explorer de Secure Chat
client.agents.update(agent["id"], category=theme, tags=[theme])

# Publish
client.agents.publish(agent["id"])

# 5. Une lecture : passe librement
question = "Quelles piscines y a-t-il dans le 8e ?"
reponse = client.agents.messages.send(agent["id"], message={"parts": [{"text": question}]})
print(f"\n> {question}\n{reponse['task']['output']['messages'][-1]['parts'][0]['text']}")

# 6. Une écriture : la tâche s'arrête (état « input-required ») et attend la validation
question = "Ajoute la piscine Saint-Charles, 1er arrondissement, rue Honnorat, horaires lun-ven 9h-19h."
task = client.agents.messages.send(agent["id"], message={"parts": [{"text": question}]})["task"]
print(f"\n> {question}\n  état : {task['status']['state']}")

if task["status"]["state"] == "input-required":
    attente = task["pendingApproval"]
    print(f"  l'agent veut appeler {attente['toolName']} avec {attente['arguments']}")
    accord = input("  Valider cette écriture ? (o/n) ").strip().lower() == "o"

    # La réponse de l'humain : même tâche (taskId), même conversation (contextId), un message de données
    task = client.agents.messages.send(agent["id"], message={
        "taskId": task["id"],
        "contextId": task["contextId"],
        "parts": [{"data": {"approved": accord, "toolCallId": attente["toolCallId"]},
                   "mediaType": "application/json"}],
    })["task"]
    print(f"  état : {task['status']['state']}")

print(task["output"]["messages"][-1]["parts"][0]["text"])
