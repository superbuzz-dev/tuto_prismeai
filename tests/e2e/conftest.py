"""Fixtures des tests e2e : connexion à la plateforme et workspace déployé (scripts/deploy.py d'abord)."""
import pytest

from prismeai_tuto import workspace
from prismeai_tuto.client import Rest, sdk
from prismeai_tuto.settings import load


@pytest.fixture(scope="session")
def settings():
    return load()


@pytest.fixture(scope="session")
def rest(settings):
    r = Rest(settings, timeout=120)
    yield r
    r.close()


@pytest.fixture(scope="session")
def client(settings):
    return sdk(settings)


@pytest.fixture(scope="session")
def ws(rest, settings):
    w = workspace.find(rest, settings.conf["workspace"]["name"])
    if w is None:
        pytest.skip("workspace non déployé : lancer scripts/deploy.py")
    return w


@pytest.fixture(scope="session")
def deployed(rest, ws):
    return workspace.get_config(rest, ws["id"]).get("deployedAgents") or {}
