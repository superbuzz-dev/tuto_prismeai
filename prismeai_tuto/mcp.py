"""Client MCP minimal (JSON-RPC 2.0 sur HTTP) : ce que fait l'agent quand il appelle un serveur MCP.

    with McpClient(url, token) as mcp:
        mcp.tools()                                   # tools/list : noms + schémas d'entrée
        mcp.call("data_count", collection_id=…, filter={"type": "voirie"})

Gère les deux formes de réponse : JSON direct, ou flux SSE (lignes « data: … »).
"""
import itertools
import json
from typing import Any

import httpx


class McpError(RuntimeError):
    pass


class McpClient:
    def __init__(self, url: str, token: str, timeout: float = 60):
        self.url = url
        self._ids = itertools.count(1)
        self._http = httpx.Client(timeout=timeout, headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json, text/event-stream"})
        self._session: dict[str, str] = {}
        self.server = self._rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                               "clientInfo": {"name": "prismeai-tuto", "version": "1"}})

    def _rpc(self, method: str, params: dict | None = None) -> Any:
        r = self._http.post(self.url, headers=self._session,
                            json={"jsonrpc": "2.0", "id": next(self._ids), "method": method, "params": params or {}})
        r.raise_for_status()
        if sid := r.headers.get("mcp-session-id"):
            self._session = {"mcp-session-id": sid}
        texte = r.text
        if "text/event-stream" in r.headers.get("content-type", ""):
            texte = next(ligne[5:] for ligne in texte.splitlines() if ligne.startswith("data:"))
        rep = json.loads(texte)
        if "error" in rep:
            raise McpError(f"{method} : {rep['error']}")
        return rep["result"]

    def tools(self) -> list[dict]:
        return self._rpc("tools/list")["tools"]

    def call(self, name: str, **arguments) -> Any:
        """tools/call ; renvoie le contenu JSON de la réponse (ou le texte s'il n'est pas JSON)."""
        res = self._rpc("tools/call", {"name": name, "arguments": arguments})
        if res.get("isError"):
            raise McpError(f"{name} : {res.get('content')}")
        if "structuredContent" in res:
            return res["structuredContent"]
        texte = "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
        try:
            return json.loads(texte)
        except ValueError:
            return texte

    def close(self):
        self._http.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
