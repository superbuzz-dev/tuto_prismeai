"""M5 — Appeler le serveur MCP de la collection en direct : ce que fait l'agent en coulisses.

    python M5/collection.py      # d'abord : la collection
    python M5/mcp_direct.py

MCP = JSON-RPC 2.0 sur HTTP : initialize, puis tools/list (les outils proposés au modèle),
puis tools/call. La réponse arrive en JSON ou en flux SSE (lignes « data: … ») : on gère les deux.
Authentification : ici le jeton personnel ; l'agent, lui, utilise une clé API de la collection
(créée par creer_agent.py), dont les droits (read / write) décident de ce qu'il peut faire.
"""
import itertools
import json
import os
import sys

import httpx
from dotenv import load_dotenv

load_dotenv()

base_url = os.environ["PRISMEAI_API_URL"].rstrip("/")
http = httpx.Client(timeout=60, headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}",
                                         "Accept": "application/json, text/event-stream"})

# La collection, retrouvée par son nom ; son serveur MCP est limité à elle seule
API = f"{base_url}/workspaces/slug:ai-collection-v3/webhooks/v1/collections"
cid = next(c["coll_id"] for c in http.get(API).json()["items"] if c["name"] == "M5_Équipements municipaux_code")
URL = f"{API}/{cid}/mcp"
ids = itertools.count(1)
session = {}


def rpc(methode: str, params: dict | None = None):
    r = http.post(URL, headers=session,
                  json={"jsonrpc": "2.0", "id": next(ids), "method": methode, "params": params or {}})
    r.raise_for_status()
    if sid := r.headers.get("mcp-session-id"):
        session["mcp-session-id"] = sid
    texte = r.text
    if "text/event-stream" in r.headers.get("content-type", ""):
        texte = next(l[5:] for l in texte.splitlines() if l.startswith("data:"))
    rep = json.loads(texte)
    if "error" in rep:
        sys.exit(f"{methode} : {rep['error']}")
    return rep["result"]


def appeler(outil: str, **arguments):
    res = rpc("tools/call", {"name": outil, "arguments": arguments})
    return res.get("structuredContent") or "".join(c.get("text", "") for c in res.get("content", []))


info = rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                          "clientInfo": {"name": "formation-prismeai", "version": "1"}})
print("Serveur :", info.get("serverInfo"))

print("\ntools/list :")
for t in rpc("tools/list")["tools"]:
    print(f"  {t['name']:18} {t.get('description', '')[:80]}")

print("\ntools/call data_count (piscines) :", appeler("data_count", filter={"type": "piscine"}))
print("tools/call data_query (8e) :")
print(json.dumps(appeler("data_query", filter={"arrondissement": 8}, limit=10), ensure_ascii=False, indent=2)[:1500])
