"""UC3 : tableau de bord des signalements par type, arrondissement et délai (console texte).

    python ucs/uc3-backoffice/tableau_de_bord.py

Deux sources, deux usages :
- « aujourd'hui » : la table vivante (variante A) par le webhook interne uc3-signalements-lister ;
- « historique »  : la collection d'analyse (variante B) par son serveur MCP limité à cette collection,
  le même que celui de l'agent : data_aggregate et data_count.
"""
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from prismeai_tuto import workspace  # noqa: E402
from prismeai_tuto.client import Rest  # noqa: E402
from prismeai_tuto.mcp import McpClient  # noqa: E402
from prismeai_tuto.settings import load  # noqa: E402

OUVERTS = {"statut": {"$in": ["nouveau", "en_cours"]}}
JOUR = 86_400_000
TRANCHES = [("< 7 j", 0, 7), ("7-30 j", 7, 30), ("30-90 j", 30, 90), ("> 90 j", 90, 100_000)]


def barres(titre, lignes):
    """lignes : [{"group": libellé, "n": nombre}] (format de data_aggregate)."""
    print(f"\n{titre}")
    total = max((x["n"] for x in lignes), default=1) or 1
    for x in sorted(lignes, key=lambda x: -x["n"]):
        libelle = "?" if x["group"] is None else x["group"]
        print(f"  {str(libelle):>10} {x['n']:>5} {'█' * round(30 * x['n'] / total)}")


def nombre(res) -> int:
    """data_count renvoie un texte « Count: 263 »."""
    return int(str(res).rsplit(" ", 1)[-1])


def main():
    s = load()
    rest = Rest(s)
    ws = workspace.find(rest, s.conf["workspace"]["name"]) or sys.exit("workspace non déployé")
    cid = (workspace.get_config(rest, ws["id"]).get("collections") or {}).get("signalements")

    # 1. Aujourd'hui (variante A) : file ouverte et retards
    r = httpx.post(f"{s.api_url}/workspaces/{ws['id']}/webhooks/uc3-signalements-lister", json={"enRetard": True, "limite": 50},
                   headers={"x-api-key": s.secret("backofficeApiKey") or ""}, timeout=120)
    r.raise_for_status()
    retards = r.json()["signalements"]
    print(f"AUJOURD'HUI — signalements ouverts depuis plus de 7 jours : {len(retards)}{'+' if len(retards) == 50 else ''}")
    for x in retards[:10]:
        print(f"  {x['numero']}  {x['type']:<9} {str(x.get('arrondissement') or '?'):>2}e  priorité {x['priorite']}  "
              f"créé {x['creeLe'][:10]}{'  ⚠ danger' if x.get('danger') else ''}")

    if not cid:
        print("\n(historique absent : lancer ucs/uc2-signalement/variante_b/importer.py)")
        return

    # 2. Historique (variante B) par MCP
    url = f"{s.api_url}/workspaces/slug:ai-collection-v3/webhooks/v1/collections/{cid}/mcp"
    with McpClient(url, s.token) as mcp:
        def agreger(champ, filtre):
            res = mcp.call("data_aggregate", filter=filtre, group_by=champ,
                           steps=[{"type": "count", "input_field": "numero", "output_field": "n"}])
            return res["results"]

        print(f"\nHISTORIQUE — collection d'analyse : {nombre(mcp.call('data_count'))} signalements")
        barres("Ouverts par type", agreger("type", OUVERTS))
        barres("Ouverts par arrondissement", agreger("arrondissement", OUVERTS))
        maintenant = time.time() * 1000
        lignes = []
        for nom, de, a in TRANCHES:
            filtre = OUVERTS | {"creeLeTs": {"$lte": maintenant - de * JOUR, "$gt": maintenant - a * JOUR}}
            lignes.append({"group": nom, "n": nombre(mcp.call("data_count", filter=filtre))})
        barres("Ouverts par ancienneté", lignes)


if __name__ == "__main__":
    main()
