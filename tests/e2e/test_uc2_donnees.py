"""UC2 — données en variantes A (app Collection) et B (produit Collections) : mêmes chiffres, mêmes protections.

Prérequis : donnees/generer_csv.py, variante_a/importer.py, variante_b/importer.py.
"""
import httpx
import pytest

from prismeai_tuto import workspace
from prismeai_tuto.mcp import McpClient

pytestmark = pytest.mark.e2e
OUVERTS_6E = {"type": "voirie", "arrondissement": 6, "statut": {"$in": ["nouveau", "en_cours"]}}


@pytest.fixture(scope="module")
def stats_a(settings, ws):
    def _stats(corps, cle=settings.secret("webhookApiKey")):
        return httpx.post(f"{settings.api_url}/workspaces/{ws['id']}/webhooks/uc2a-signalements-stats",
                          json=corps, headers={"x-api-key": cle} if cle else {}, timeout=60)
    return _stats


@pytest.fixture(scope="module")
def collection_b(rest, ws):
    cid = (workspace.get_config(rest, ws["id"]).get("collections") or {}).get("signalements")
    if not cid:
        pytest.skip("variante B non importée : lancer variante_b/importer.py")
    return cid


def total(lignes) -> int:
    return sum(x["n"] for x in lignes)


def test_stats_a_protegees(stats_a):
    assert stats_a({"groupBy": "type"}, cle=None).status_code == 401
    assert stats_a({"groupBy": "type"}, cle="mauvaise").status_code == 401
    assert stats_a({"groupBy": "adresse"}).status_code == 400          # champ hors liste blanche
    assert stats_a({"groupBy": "type) or (1"}).status_code == 400


def test_a_et_b_donnent_les_memes_chiffres(stats_a, settings, collection_b):
    a = stats_a({"groupBy": "statut", "filtre": OUVERTS_6E | {"canal": "historique"}})
    assert a.status_code == 200, a.text
    url = settings.api_url + "/workspaces/slug:ai-collection-v3/webhooks/ai-collection/mcp"
    with McpClient(url, settings.token) as mcp:
        noms = {t["name"] for t in mcp.tools()}
        assert {"data_count", "data_aggregate", "data_query"} <= noms
        b = mcp.call("data_aggregate", collection_id=collection_b, filter=OUVERTS_6E, group_by="statut",
                     steps=[{"type": "count", "input_field": "numero", "output_field": "n"}])
    assert total(a.json()) == total(b["results"]) > 0
