"""M4 — Créer « Démarches usagers sécurisé » : le prompt de M3 + les garde-fous de agent-securise/.

    python M4/deployer.py
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import client, deployer_agent  # noqa: E402

ICI = Path(__file__).resolve().parent
shutil.copy(ICI.parent / "M3" / "agent" / "AGENT.md", ICI / "agent-securise" / "AGENT.md")  # même prompt que M3
deployer_agent(client(), ICI / "agent-securise")
