"""M2 — Créer (ou mettre à jour) l'agent « Support Prisme.ai » depuis agent/ et le publier.

    python M2/creer_base.py   # d'abord : la base doc + FAQ
    python M2/deployer.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import client, deployer_agent  # noqa: E402

deployer_agent(client(), Path(__file__).resolve().parent / "agent")
