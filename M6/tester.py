"""M6 — Envoyer les 3 tickets de tickets/ à l'orchestrateur et afficher sa réponse.

    python M6/tester.py
    python M6/tester.py M6/tickets/2-depassement.txt

Attendu : 1 conforme ; 2 non conforme (> 25 € par personne) ; 3 à vérifier (4 couverts, invités non nommés).
La trace des délégations (orchestrateur → 3 sous-agents) se lit dans la conversation, côté console.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import agent_par_nom, client, demander  # noqa: E402

tickets = [Path(t) for t in sys.argv[1:]] or sorted((Path(__file__).resolve().parent / "tickets").glob("*.txt"))
c = client()
orch = agent_par_nom(c, "Frais - Orchestrateur") or sys.exit("Lancer d'abord create_agent.py frais-orchestrateur")

for t in tickets:
    texte, contexte, usage = demander(c, orch["id"], "Voici mon justificatif :\n\n" + t.read_text(encoding="utf-8"))
    print(f"\n{'=' * 70}\n{t.name}  (conversation {contexte}, tokens {usage.get('total_tokens', '?')})\n{texte}")
