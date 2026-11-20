"""UC2 variante A (M7 / M14) : les signalements historiques dans l'APP Collection du workspace,
par des automatisations (module Collection) déclenchées depuis Python.

    python ucs/uc2-signalement/donnees/generer_csv.py            # d'abord : le CSV
    python ucs/uc2-signalement/variante_a/importer.py

1. webhook uc2a-signalements-stats (groupBy canal) : historique déjà importé ? → rien n'est refait ;
2. webhook uc2a-signalements-importer : lots de 200 (Signalements.insertMany) ;
3. webhook uc2a-signalements-stats : par type, par statut, voirie ouverts du 6e.

Même résultat que variante_b/importer.py ; à comparer : où vit le schéma, qui voit les données,
ce qui est versionné dans git, ce qu'un agent peut interroger (docs/choix-donnees-A-B.md).
"""
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "ucs" / "uc2-signalement" / "variante_b"))

from importer import lire_csv  # noqa: E402  (même lecture typée du CSV que la variante B)

from prismeai_tuto import workspace  # noqa: E402
from prismeai_tuto.client import Rest  # noqa: E402
from prismeai_tuto.settings import load  # noqa: E402

LOT = 200


def main():
    s = load()
    ws = workspace.find(Rest(s), s.conf["workspace"]["name"])
    if ws is None:
        sys.exit("Workspace absent : lancer d'abord scripts/deploy.py")
    http = httpx.Client(base_url=f"{s.api_url}/workspaces/{ws['id']}/webhooks", timeout=120,
                        headers={"x-api-key": s.secret("webhookApiKey") or ""})

    def webhook(slug: str, corps: dict):
        r = http.post(slug, json=corps)
        if r.is_error:
            sys.exit(f"{slug} → {r.status_code} : {r.text[:300]}")
        return r.json()

    def stats(group_by: str, filtre: dict | None = None) -> dict:
        lignes = webhook("uc2a-signalements-stats", {"groupBy": group_by, "filtre": filtre or {}})
        return {x.get(group_by, x.get("group", x.get("_id"))): x["n"] for x in lignes}

    lignes = lire_csv()
    deja = stats("canal").get("historique", 0)
    if deja:
        print(f"{deja} signalements historiques déjà présents : import ignoré")
    else:
        debut = time.time()
        for i in range(0, len(lignes), LOT):
            webhook("uc2a-signalements-importer", {"records": lignes[i:i + LOT]})
        print(f"{len(lignes)} signalements importés en {time.time() - debut:.1f} s")

    print("\nPar type :", stats("type", {"canal": "historique"}))
    print("Par statut :", stats("statut", {"canal": "historique"}))
    ouverts = {"canal": "historique", "type": "voirie", "arrondissement": 6, "statut": {"$in": ["nouveau", "en_cours"]}}
    print("Voirie ouverts dans le 6e :", stats("statut", ouverts))


if __name__ == "__main__":
    main()
