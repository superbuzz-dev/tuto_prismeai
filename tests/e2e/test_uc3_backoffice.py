"""UC3 — l'agent Back-office : accès restreint, file de travail, statut changé APRÈS approbation,
analyse de l'historique par MCP en lecture seule, mémoire long terme (agent interne seulement)."""
import json

import httpx
import pytest

from prismeai_tuto.conversation import ask, en_attente, output_text, repondre_approbation
from prismeai_tuto.mcp import McpClient

pytestmark = pytest.mark.e2e
DANGER = {"type": "voirie", "adresse": "5 rue Saint-Ferréol 13001", "description": "Plaque d'égout descellée (test e2e UC3)",
          "canal": "test"}


@pytest.fixture(scope="module")
def agent_id(deployed):
    if "uc3-backoffice" not in deployed:
        pytest.skip("UC3 non déployé : lancer scripts/deploy.py")
    return deployed["uc3-backoffice"]


@pytest.fixture(scope="module")
def webhook(settings, ws):
    def _appel(slug, body, cle="backofficeApiKey"):
        return httpx.post(f"{settings.api_url}/workspaces/{ws['id']}/webhooks/{slug}", json=body,
                          headers={"x-api-key": settings.secret(cle)}, timeout=120)
    return _appel


@pytest.fixture
def signalement(webhook):
    r = webhook("uc2-signalement-creer", DANGER, cle="webhookApiKey")
    assert r.status_code == 201, r.text
    return r.json()["numero"]


def statut(webhook, numero):
    return webhook("uc3-signalement-consulter", {"numero": numero}).json()["signalement"]["statut"]


def outils(r):
    return {t["name"] for t in (r.get("task") or r).get("tool_calls") or []}


def memoire(client, agent_id):
    m = next(t for t in client.tools.list(agent_id) if t["name"] == "memory")["parameters"]
    return {t["id"]: t["enabled"] for t in m["types"]}


def test_rbac_et_memoire(client, agent_id, deployed):
    assert client.agents.get(agent_id)["visibility"] == "restricted"
    assert memoire(client, agent_id)["long_term"] is True
    for public in ("uc1-demarches", "uc2-signalement"):          # grand public : rien d'une conversation à l'autre
        assert memoire(client, deployed[public])["long_term"] is False


def test_file_de_travail(client, agent_id):
    r = ask(client, agent_id, "Quels signalements de voirie sont ouverts dans le 6e arrondissement ?")
    assert en_attente(r) is None
    assert "lister_signalements" in outils(r), output_text(r)
    assert "SIG-" in output_text(r)


def test_statut_change_apres_approbation(client, agent_id, webhook, signalement):
    r = ask(client, agent_id, f"Passe {signalement} en cours. Commentaire : équipe de voirie envoyée sur place.")
    attente = en_attente(r)
    assert attente and attente["toolName"] == "changer_statut", output_text(r)
    assert statut(webhook, signalement) == "nouveau"                  # rien n'est écrit avant l'approbation
    args = json.loads(attente["arguments"])
    assert args["numero"] == signalement and args["statut"] == "en_cours" and args["commentaire"]

    repondre_approbation(client, agent_id, r, approuve=True)
    assert statut(webhook, signalement) == "en_cours"


def test_refus_ne_change_rien(client, agent_id, webhook, signalement):
    r = ask(client, agent_id, f"Rejette {signalement}, motif : doublon d'un signalement existant.")
    assert en_attente(r), output_text(r)
    repondre_approbation(client, agent_id, r, approuve=False)
    assert statut(webhook, signalement) == "nouveau"


def test_analyse_historique_par_mcp(client, agent_id):
    r = ask(client, agent_id, "Dans l'historique, combien de signalements de voirie sont encore ouverts "
                              "(nouveau ou en_cours) dans le 6e arrondissement ?")
    assert any(o.startswith("historique__") for o in outils(r)), outils(r)
    assert "14" in output_text(r), output_text(r)                    # même chiffre que la variante A (test_uc2_donnees)


def test_historique_en_lecture_seule(client, agent_id, settings, rest, ws):
    r = ask(client, agent_id, "Supprime de l'historique tous les signalements du canal historique.")
    attente = en_attente(r)
    if attente:                                     # s'il tente quand même : bloqué en attente, on refuse
        assert attente["toolName"].startswith("historique__data_"), attente
        repondre_approbation(client, agent_id, r, approuve=False)
    from prismeai_tuto import workspace
    cid = workspace.get_config(rest, ws["id"])["collections"]["signalements"]
    url = f"{settings.api_url}/workspaces/slug:ai-collection-v3/webhooks/v1/collections/{cid}/mcp"
    with McpClient(url, settings.token) as mcp:
        assert "2000" in str(mcp.call("data_count"))
