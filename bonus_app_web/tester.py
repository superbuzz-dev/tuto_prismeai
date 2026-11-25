"""Bonus — Tester la chaîne sans navigateur, puis la retrouver dans les événements (prépare M9).

    python bonus_app_web/tester.py "Comment inscrire mon enfant à la cantine ?"

On émet nous-mêmes l'événement que le formulaire de la page émet (question-posee), puis on lit les événements
du workspace qui portent le même correlationId : question-posee → automatisation → reponse-prete.
Ce sont les lignes que montre l'Activité dans la console.
"""
import os
import sys
import time

import httpx
from dotenv import load_dotenv

load_dotenv()

http = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=60,
)
ws = os.environ["WORKSPACE_ID"]
question = " ".join(sys.argv[1:]) or "Quels documents faut-il pour une carte d'identité ?"

# 1. Émettre l'événement, comme le bouton « Envoyer » de la page
r = http.post(f"/workspaces/{ws}/events", json={"events": [{"type": "question-posee", "payload": {"question": question}}]})
r.raise_for_status()
correlation = r.json()[0]["source"]["correlationId"]
print(f"> {question}\n  correlationId {correlation}\n")

# 2. Attendre la réponse de l'agent : le dernier reponse-prete de cette chaîne (le premier = « Recherche… »)
for _ in range(20):
    time.sleep(5)
    evenements = http.get(f"/workspaces/{ws}/events", params={"source.correlationId": correlation}).json()["result"]["events"]
    reponses = [e for e in evenements if e["type"] == "reponse-prete"]
    if len(reponses) >= 2:
        break
else:
    sys.exit("Pas de réponse après 100 s : lire l'exécution de Bonus_repondre_code dans l'Activité.")

# 3. La chaîne, dans l'ordre (l'API renvoie les plus récents d'abord)
print("Chaîne d'événements :")
for e in reversed(evenements):
    print(f"  {e['createdAt'][11:19]}  {e['type']}")
reponse = max(reponses, key=lambda e: e["createdAt"])
print("\n" + reponse["payload"]["content"])
