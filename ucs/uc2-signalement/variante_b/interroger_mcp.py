"""UC2 variante B (M14) : interroger la collection par MCP, comme le fera un agent.

    python ucs/uc2-signalement/variante_b/interroger_mcp.py

1. initialize + tools/list : les outils que la plateforme proposerait au modèle ;
2. tools/call data_count     : signalements voirie ouverts dans le 6e arrondissement ;
3. tools/call data_aggregate : répartition par arrondissement des signalements ouverts ;
4. tools/call data_query     : les 5 plus anciens signalements dangereux encore ouverts.

Le serveur MCP global du produit Collections donne accès à TOUTES les collections de son propriétaire.
L'URL …/v1/collections/<id>/mcp le limite à une collection : c'est celle de l'agent interne (UC3).
Jamais de MCP Collections sur l'agent grand public (UC2).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from prismeai_tuto import workspace  # noqa: E402
from prismeai_tuto.client import Rest  # noqa: E402
from prismeai_tuto.mcp import McpClient  # noqa: E402
from prismeai_tuto.settings import load  # noqa: E402

OUVERTS = {"statut": {"$in": ["nouveau", "en_cours"]}}


def main():
    s = load()
    rest = Rest(s)
    ws = workspace.find(rest, s.conf["workspace"]["name"])
    cid = (workspace.get_config(rest, ws["id"]).get("collections") or {}).get("signalements") if ws else None
    if not cid:
        sys.exit("Collection absente : lancer d'abord variante_b/importer.py")

    url = s.api_url + "/workspaces/slug:ai-collection-v3/webhooks/ai-collection/mcp"
    with McpClient(url, s.token) as mcp:
        print(f"Serveur : {mcp.server['serverInfo']['name']} {mcp.server['serverInfo']['version']}")
        print("Outils :", ", ".join(t["name"] for t in mcp.tools()))

        n = mcp.call("data_count", collection_id=cid, filter=OUVERTS | {"type": "voirie", "arrondissement": 6})
        print(f"\nVoirie ouverts dans le 6e : {n}")

        r = mcp.call("data_aggregate", collection_id=cid, filter=OUVERTS, group_by="arrondissement",
                     steps=[{"type": "count", "input_field": "numero", "output_field": "n"}])
        lignes = sorted(r["results"], key=lambda x: -x["n"]) if isinstance(r, dict) else r
        print("Ouverts par arrondissement :", ", ".join(f"{x['group']}e {x['n']}" for x in lignes))

        r = mcp.call("data_query", collection_id=cid, filter=OUVERTS | {"danger": True},
                     sort={"creeLeTs": 1}, limit=5, fields=["numero", "type", "arrondissement", "creeLe"])
        print("Dangereux ouverts, les plus anciens :")
        for x in (r.get("records") if isinstance(r, dict) else r) or []:
            print(f"  {x['numero']}  {x['type']:9} {x['arrondissement']:>2}e  depuis {x['creeLe'][:10]}")


if __name__ == "__main__":
    main()
