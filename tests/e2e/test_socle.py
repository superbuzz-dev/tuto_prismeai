"""Socle (M2) : le workspace est déployé, sa config et son secret sont en place, le webhook répond."""
import pytest

from prismeai_tuto import workspace

pytestmark = pytest.mark.e2e


def test_config_et_secret(rest, ws, settings):
    conf = workspace.get_config(rest, ws["id"])
    assert conf["ville"] == "Marseille"
    secrets = rest.get(f"/workspaces/{ws['id']}/security/secrets")
    for name in settings.conf["secrets"]:
        assert name in secrets, f"secret {name} absent du coffre"


def test_webhook_bonjour(rest, ws):
    r = rest.post(f"/workspaces/{ws['id']}/webhooks/bonjour", json={"prenom": "Alice"})
    assert r == "Bonjour Alice, bienvenue sur les services de la Ville de Marseille !"
