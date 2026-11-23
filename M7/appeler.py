"""M7 — Appeler l'automatisation (webhook) depuis Python et gérer les erreurs.

    python M7/appeler.py "Comment inscrire mon enfant à la cantine ?"

Erreurs gérées : réseau / délai, 400 (question manquante), 502 (l'agent a échoué : non publié → 403…),
réponse vide (l'automatisation est « Valide » mais l'agent n'a rien dit).
L'appelant ne sait pas quel agent ni quelle source répond : changer de source = M7/deployer.py --agent.
"""
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import api_url, workspace_id  # noqa: E402

URL = f"{api_url()}/workspaces/{workspace_id()}/webhooks/demander"
question = " ".join(sys.argv[1:]) or "Quels documents faut-il pour une carte d'identité ?"

try:
    r = httpx.post(URL, json={"question": question}, timeout=120)
except httpx.HTTPError as e:
    sys.exit(f"Appel impossible ({type(e).__name__}) : {e}")

try:
    data = r.json()
except ValueError:
    sys.exit(f"Réponse non JSON ({r.status_code}) : {r.text[:300]}")

if r.status_code == 400:
    sys.exit(f"Requête refusée : {data.get('message')}")
if r.is_error or "erreur" in data:
    sys.exit(f"Échec côté plateforme ({r.status_code}) : {data}")
if not data.get("reponse"):
    sys.exit(f"Automatisation exécutée mais réponse vide — lire sendMessage › output dans l'Activité : {data}")

print(f"> {data['question']}\n\n{data['reponse']}\n\n(agent {data['agent']}, conversation {data['conversation']})")
