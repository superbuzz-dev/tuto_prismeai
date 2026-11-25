"""M6 — Envoyer les 3 tickets de tickets/ à l'orchestrateur et afficher sa réponse.

    python M6/tester.py          # l'orchestrateur créé par creer_agents.py (suffixe _code)
    python M6/tester.py yml      # celui de la variante tech2/ (suffixe _yml)

Attendu : 1 conforme ; 2 non conforme (> 25 € par personne) ; 3 à vérifier (4 couverts, invités non nommés).
La trace des délégations (orchestrateur → 3 sous-agents) se lit dans la conversation, côté console.
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

suffixe = sys.argv[1] if len(sys.argv) > 1 else "code"
nom = f"M6_Frais - Orchestrateur_{suffixe}"
orchestrateur = next(a for a in client.agents.list() if a["name"] == nom)

for ticket in sorted((Path(__file__).parent / "tickets").glob("*.txt")):
    reponse = client.agents.messages.send(
        orchestrateur["id"],
        message={"parts": [{"text": "Voici mon justificatif :\n\n" + ticket.read_text(encoding="utf-8")}]},
    )
    print(f"\n{'=' * 70}\n{ticket.name}\n{reponse['task']['output']['messages'][-1]['parts'][0]['text']}")
