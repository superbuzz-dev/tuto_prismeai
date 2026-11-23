"""M5 — Créer l'agent « Équipements municipaux » relié au serveur MCP de la collection.

    python M5/collection.py   # d'abord : la collection (écrit COLLECTION_ID dans .env)
    python M5/deployer.py
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import api_url, client, deployer_agent, env  # noqa: E402

os.environ["MCP_URL"] = f"{api_url()}/workspaces/slug:ai-collection-v3/webhooks/v1/collections/{env('COLLECTION_ID')}/mcp"
env("COLLECTION_API_KEY")   # clé créée dans l'onglet Partage de la collection, à mettre dans .env
deployer_agent(client(), Path(__file__).resolve().parent / "agent")
