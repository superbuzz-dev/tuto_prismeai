"""UC2 variante B (M7 / M14) : les signalements historiques dans le PRODUIT Collections, par son API REST.

    python ucs/uc2-signalement/donnees/generer_csv.py            # d'abord : le CSV
    python ucs/uc2-signalement/variante_b/importer.py            # crée la collection, importe, agrège
    python ucs/uc2-signalement/variante_b/importer.py --forcer   # recrée la collection et réimporte

1. la collection est retrouvée par son id, enregistré dans la config du workspace
   (config.value.collections.signalements) ; absente → créée avec les colonnes de donnees/schema.yml ;
2. import par lots de 100 (POST …/data {records}) ; déjà importée → rien n'est refait ;
3. agrégations côté serveur : par type et statut, et les signalements voirie ouverts du 6e.

Comparer avec variante_a/importer.py : même opération via une automatisation du workspace.
"""
import argparse
import csv
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from prismeai_tuto import workspace  # noqa: E402
from prismeai_tuto.client import ApiError, Rest  # noqa: E402
from prismeai_tuto.settings import load  # noqa: E402

DONNEES = Path(__file__).resolve().parent.parent / "donnees"
SCHEMA = yaml.safe_load((DONNEES / "schema.yml").read_text(encoding="utf-8"))["colonnes"]
CSV = DONNEES / "build" / "historique.csv"
API = "/workspaces/slug:ai-collection-v3/webhooks/v1/collections"
CLE = "signalements"
LOT = 100


def lire_csv() -> list[dict]:
    """CSV → enregistrements typés selon le schéma (le CSV ne connaît que du texte)."""
    conv = {"integer": int, "double": float, "boolean": lambda v: v == "True", "text": str, "datetime": str}
    if not CSV.exists():
        sys.exit(f"{CSV} absent : lancer d'abord donnees/generer_csv.py")
    with CSV.open(encoding="utf-8") as f:
        return [{k: (conv[SCHEMA[k]["type_b"]](v) if v != "" else None) for k, v in ligne.items()}
                for ligne in csv.DictReader(f)]


def collection(rest: Rest, ws_id: str, forcer: bool) -> tuple[str, bool]:
    """(id, créée) : par l'id enregistré dans la config, sinon création."""
    cid = (workspace.get_config(rest, ws_id).get("collections") or {}).get(CLE)
    if cid and forcer:
        rest.delete(f"{API}/{cid}")
        print(f"Collection {cid} supprimée (--forcer)")
        cid = None
    if cid:
        try:
            rest.get(f"{API}/{cid}")
            return cid, False
        except ApiError as e:
            if e.status != 404:
                raise
            print(f"Collection {cid} enregistrée mais introuvable : elle sera recréée")
    c = rest.post(API, json={
        "name": "Marseille - Signalements (UC2 variante B)",
        "description": "Signalements sur la voie publique, historique fictif du tuto Prisme.ai",
        "properties": {k: {"type": v["type_b"], "nullable": True} for k, v in SCHEMA.items()},
    })
    workspace.merge_config(rest, ws_id, {"collections": {CLE: c["collection_id"]}})   # id enregistré aussitôt
    return c["collection_id"], True


def agreger(rest: Rest, cid: str, group_by: str, filtre: dict | None = None):
    corps = {"group_by": group_by, "steps": [{"type": "count", "input_field": "numero", "output_field": "n"}]}
    if filtre:
        corps["filter"] = filtre
    return rest.post(f"{API}/{cid}/data/aggregate", json=corps)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--forcer", action="store_true", help="supprimer la collection et tout réimporter")
    a = p.parse_args()

    s = load()
    rest = Rest(s, timeout=120)
    ws = workspace.find(rest, s.conf["workspace"]["name"])
    if ws is None:
        sys.exit("Workspace absent : lancer d'abord scripts/deploy.py")

    lignes = lire_csv()
    cid, creee = collection(rest, ws["id"], a.forcer)
    print(f"Collection {'créée' if creee else 'existante'} : {cid}")

    # GET …/data renvoie le nombre de la PAGE, pas le total : on compte par agrégation
    deja = sum(x["n"] for x in agreger(rest, cid, "canal")["results"])
    if deja and not creee:
        print(f"{deja} enregistrements déjà présents : import ignoré (--forcer pour réimporter)")
    else:
        debut = time.time()
        for i in range(0, len(lignes), LOT):
            rest.post(f"{API}/{cid}/data", json={"records": lignes[i:i + LOT]})
            print(f"\r  importés : {min(i + LOT, len(lignes))}/{len(lignes)}", end="", flush=True)
        print(f"\n  {len(lignes)} enregistrements en {time.time() - debut:.1f} s")

    print("\nPar type :", agreger(rest, cid, "type"))
    print("Par statut :", agreger(rest, cid, "statut"))
    ouverts = {"type": "voirie", "arrondissement": 6, "statut": {"$in": ["nouveau", "en_cours"]}}
    print("Voirie ouverts dans le 6e :", agreger(rest, cid, "statut", ouverts))


if __name__ == "__main__":
    try:
        main()
    except ApiError as e:
        sys.exit(f"Erreur API : {e}")
