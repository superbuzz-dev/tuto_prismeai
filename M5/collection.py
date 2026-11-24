"""M5 — La collection « M5_Équipements municipaux_code » du produit Collections, par son API REST.

    python M5/collection.py                 # crée la collection si besoin, importe le CSV, lit
    python M5/collection.py --ajouter       # écrit en plus un enregistrement (piscine de test)

Le SDK ne couvre pas Collections : on passe par l'API REST (httpx), avec le même jeton.
Pièges : la création exige `properties` ; l'id s'appelle `coll_id` dans la liste ;
GET …/data renvoie « count » = taille de la PAGE, pas le total.
"""
import csv
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv()

http = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=60,
)
API = "/workspaces/slug:ai-collection-v3/webhooks/v1/collections"

nom = "M5_Équipements municipaux_code"
fichier_csv = Path(__file__).parent / "donnees" / "equipements.csv"

# Déjà là ? On ne crée pas de doublon.
collection = next((c for c in http.get(API).json()["items"] if c["name"] == nom), None)

if collection is None:
    # Create a collection : les colonnes et leur type
    r = http.post(API, json={
        "name": nom,
        "description": "Équipements municipaux de Marseille (M5)",
        "properties": {
            "nom": {"type": "text"},
            "type": {"type": "text"},
            "arrondissement": {"type": "integer"},
            "adresse": {"type": "text"},
            "horaires": {"type": "text"},
        },
    })
    r.raise_for_status()
    cid = r.json()["collection_id"]
    print("Collection créée :", cid)

    # Insert records : les lignes du CSV
    with fichier_csv.open(encoding="utf-8") as f:
        lignes = [{**ligne, "arrondissement": int(ligne["arrondissement"])} for ligne in csv.DictReader(f)]
    http.post(f"{API}/{cid}/data", json={"records": lignes}).raise_for_status()
    print(f"  {len(lignes)} équipements importés depuis {fichier_csv.name}")
else:
    cid = collection["coll_id"]
    print("Collection déjà existante :", cid)

# Écriture
if "--ajouter" in sys.argv:
    http.post(f"{API}/{cid}/data", json={"records": [
        {"nom": "Piscine de test", "type": "piscine", "arrondissement": 8, "adresse": "à supprimer", "horaires": "—"},
    ]}).raise_for_status()
    print("Enregistrement « Piscine de test » ajouté")

# Lecture : les piscines du 8e
r = http.get(f"{API}/{cid}/data", params={"limit": 100})
print("\nPiscines du 8e :")
for e in r.json()["records"]:
    if e["type"] == "piscine" and e["arrondissement"] == 8:
        print(f"  {e['nom']} — {e['adresse']} — {e['horaires']}")

# Agrégation côté serveur : nombre d'équipements par type
r = http.post(f"{API}/{cid}/data/aggregate", json={
    "group_by": "type",
    "steps": [{"type": "count", "input_field": "nom", "output_field": "n"}],
})
print("Par type :", ", ".join(f"{x['group']} {x['n']}" for x in r.json()["results"]))

print(f"\nURL du serveur MCP (limitée à cette collection) :\n  {os.environ['PRISMEAI_API_URL'].rstrip('/')}{API}/{cid}/mcp")
