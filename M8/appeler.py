"""M8 — Appeler l'automatisation (webhook) depuis Python et gérer les erreurs.

    python M8/appeler.py "Comment inscrire mon enfant à la cantine ?"
    python M8/appeler.py --yml "Comment inscrire mon enfant à la cantine ?"   # celle de tech2/

L'appelant ne connaît que l'URL : il ne sait pas quel agent ni quelle source répond.
Erreurs gérées : réseau / délai, 400 (question manquante), 502 (l'agent a échoué : non publié → 403…),
réponse vide (l'automatisation est « Valide » mais l'agent n'a rien dit).
"""
import os
import sys

import httpx
from dotenv import load_dotenv

load_dotenv()

args = sys.argv[1:]
suffixe = "yml" if args[:1] == ["--yml"] else "code"
question = " ".join(a for a in args if a != "--yml") or "Quels documents faut-il pour une carte d'identité ?"
url = f"{os.environ['PRISMEAI_API_URL'].rstrip('/')}/workspaces/{os.environ['WORKSPACE_ID']}/webhooks/M8_demander_{suffixe}"

try:
    r = httpx.post(url, json={"question": question}, timeout=120)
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
    sys.exit(f"Automatisation exécutée mais réponse vide : lire sendMessage › output dans l'Activité : {data}")

print(f"> {data['question']}\n\n{data['reponse']}\n\n(conversation {data['conversation']})")
