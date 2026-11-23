"""M6 — Créer (ou mettre à jour) un agent de la chaîne de frais depuis agents/<nom>/.

    python M6/create_agent.py frais-extracteur
    python M6/create_agent.py frais-controleur
    python M6/create_agent.py frais-redacteur
    python M6/create_agent.py frais-orchestrateur     # en dernier : échoue si un sous-agent manque

agent.yml : profil, modèle, sub_agents (noms affichés), access (ignoré ici : voir apply_acl.py).
AGENT.md  : le prompt.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import client, deployer_agent  # noqa: E402

if len(sys.argv) != 2:
    sys.exit("Usage : python M6/create_agent.py <frais-…>")
dossier = Path(__file__).resolve().parent / "agents" / sys.argv[1]
if not dossier.is_dir():
    sys.exit(f"Dossier introuvable : {dossier}")
deployer_agent(client(), dossier)
