"""M5 — La collection « équipements municipaux » du produit Collections, par son API REST.

    python M5/collection.py                 # crée la collection si besoin, importe le CSV, lit
    python M5/collection.py --ajouter       # écrit un enregistrement (piscine de test)

L'id de la collection est écrit dans .env (COLLECTION_ID) : M5/mcp_direct.py et M5/deployer.py le relisent.
Pièges : GET …/data renvoie « count » = taille de la PAGE, pas le total ; la création exige `properties`.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import RACINE, env, rest  # noqa: E402

NOM = "Équipements municipaux"
API = "/workspaces/slug:ai-collection-v3/webhooks/v1/collections"
CSV = Path(__file__).resolve().parent / "donnees" / "equipements.csv"
COLONNES = {"nom": "text", "type": "text", "arrondissement": "integer", "adresse": "text", "horaires": "text"}

p = argparse.ArgumentParser()
p.add_argument("--ajouter", action="store_true", help="écrire un enregistrement de test")
args = p.parse_args()
http = rest()


def ok(r):
    if r.is_error:
        sys.exit(f"{r.request.method} {r.request.url.path} → {r.status_code} : {r.text[:300]}")
    return r.json() if r.content else None


# 1. La collection : id lu dans .env, sinon création + import du CSV
cid = env("COLLECTION_ID", obligatoire=False)
if cid and http.get(f"{API}/{cid}").status_code == 404:
    print(f"Collection {cid} introuvable : elle sera recréée")
    cid = ""
if not cid:
    c = ok(http.post(API, json={"name": NOM, "description": "Équipements de la Ville de Marseille (M5)",
                                "properties": {k: {"type": t, "nullable": True} for k, t in COLONNES.items()}}))
    cid = c.get("collection_id") or c.get("id")
    env_file = RACINE / ".env"
    texte = env_file.read_text(encoding="utf-8")
    texte = re.sub(r"^COLLECTION_ID=.*$", f"COLLECTION_ID={cid}", texte, flags=re.M) \
        if "COLLECTION_ID=" in texte else texte.rstrip("\n") + f"\nCOLLECTION_ID={cid}\n"
    env_file.write_text(texte, encoding="utf-8")
    print(f"Collection créée : {cid} (COLLECTION_ID écrit dans .env)")

    with CSV.open(encoding="utf-8") as f:
        lignes = [{**l, "arrondissement": int(l["arrondissement"])} for l in csv.DictReader(f)]
    ok(http.post(f"{API}/{cid}/data", json={"records": lignes}))
    print(f"{len(lignes)} équipements importés depuis {CSV.name}")
else:
    print(f"Collection existante : {cid}")

# 2. Écriture
if args.ajouter:
    ok(http.post(f"{API}/{cid}/data", json={"records": [
        {"nom": "Piscine de test", "type": "piscine", "arrondissement": 8, "adresse": "à supprimer", "horaires": "—"}]}))
    print("Enregistrement « Piscine de test » ajouté")

# 3. Lecture : les piscines du 8e, puis un comptage par type (agrégation côté serveur)
data = ok(http.get(f"{API}/{cid}/data", params={"limit": 100}))
records = data.get("records") or data.get("data") or []
print("\nPiscines du 8e :")
for r in records:
    if r.get("type") == "piscine" and r.get("arrondissement") == 8:
        print(f"  {r['nom']} — {r['adresse']} — {r['horaires']}")

agg = ok(http.post(f"{API}/{cid}/data/aggregate", json={
    "group_by": "type", "steps": [{"type": "count", "input_field": "nom", "output_field": "n"}]}))
print("Par type :", ", ".join(f"{x['group']} {x['n']}" for x in agg.get("results", [])))
print(f"\nURL du serveur MCP (limitée à cette collection) :\n  {http.base_url}{API}/{cid}/mcp")
