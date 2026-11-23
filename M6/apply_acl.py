"""M6 — Appliquer les droits (section access: de agent.yml) sur un ou plusieurs agents de frais.

    python M6/apply_acl.py frais-*            # le shell développe en frais-controleur, frais-extracteur…
    python M6/apply_acl.py frais-orchestrateur

frais-admin = tous les agents ; frais-utilisateurs = l'orchestrateur seul.
Un utilisateur de frais-utilisateurs qui ouvre directement « Frais - Contrôleur » doit être refusé.
"""
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import agent_par_nom, client  # noqa: E402

AGENTS = Path(__file__).resolve().parent / "agents"
noms = [Path(n).name for n in sys.argv[1:]]
if not noms:
    sys.exit("Usage : python M6/apply_acl.py <frais-…> [<frais-…> …]")
if noms == ["frais-*"]:          # motif non développé par le shell (ex. depuis l'IDE)
    noms = sorted(d.name for d in AGENTS.glob("frais-*"))

c = client()
for nom in noms:
    d = yaml.safe_load((AGENTS / nom / "agent.yml").read_text(encoding="utf-8"))
    agent = agent_par_nom(c, d["name"]) or sys.exit(f"{d['name']} absent : lancer create_agent.py {nom}")
    for regle in d.get("access") or []:
        c.access.grant(agent["id"], principal_type=regle["type"], principal_id=regle["id"], role_slug=regle["role"])
    print(f"\n{d['name']} — droits actuels :")
    for a in c.access.list(agent["id"]):
        print(f"  {a['principal_type']:6} {a.get('email') or a['principal_id']:40} {a['role_slug']}")
