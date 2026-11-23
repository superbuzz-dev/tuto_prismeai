"""M5 — Appeler le serveur MCP de la collection en direct : ce que fait l'agent en coulisses.

    python M5/mcp_direct.py

MCP = JSON-RPC 2.0 sur HTTP : initialize, puis tools/list (les outils proposés au modèle),
puis tools/call. La réponse arrive en JSON ou en flux SSE (lignes « data: … ») : on gère les deux.
Authentification : la clé API créée dans l'onglet Partage (COLLECTION_API_KEY dans .env) ;
sa portée (lecture seule / écriture) décide de ce que l'agent peut faire. À défaut, le jeton personnel.
"""
import itertools
import json
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import api_url, env  # noqa: E402

URL = f"{api_url()}/workspaces/slug:ai-collection-v3/webhooks/v1/collections/{env('COLLECTION_ID')}/mcp"
CLE = env("COLLECTION_API_KEY", obligatoire=False) or env("PRISMEAI_ACCESS_TOKEN")
ids = itertools.count(1)
http = httpx.Client(timeout=60, headers={"Authorization": f"Bearer {CLE}",
                                         "Accept": "application/json, text/event-stream"})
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
