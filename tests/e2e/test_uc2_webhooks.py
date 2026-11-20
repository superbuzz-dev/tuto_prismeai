"""UC2 — webhooks publics de signalement : sécurité d'abord, puis le parcours créer → suivre."""
import re

import httpx
import pytest

pytestmark = pytest.mark.e2e
VALIDE = {"type": "eclairage", "adresse": "40 boulevard Longchamp 13001", "description": "Lampadaire éteint (test e2e)",
          "canal": "test"}


@pytest.fixture(scope="module")
def appel(settings, ws):
    base = f"{settings.api_url}/workspaces/{ws['id']}/webhooks"
    cle = settings.secret("webhookApiKey")

    def _appel(slug, body, cle_api: str | None = cle):
        headers = {"x-api-key": cle_api} if cle_api is not None else {}
        return httpx.post(f"{base}/{slug}", json=body, headers=headers, timeout=60)
    return _appel


@pytest.mark.parametrize("slug", ["uc2-signalement-creer", "uc2-signalement-suivre"])
@pytest.mark.parametrize("cle", [None, "", "mauvaise-cle"])
def test_sans_cle_valide_refuse(appel, slug, cle):
    r = appel(slug, VALIDE | {"numero": "SIG-20260101-ABCDEF"}, cle_api=cle)
    assert r.status_code == 401, r.text


def test_signalement_invalide_detaille(appel):
    r = appel("uc2-signalement-creer", {"type": "ovni", "adresse": "x"})
    assert r.status_code == 400
    assert r.json()["erreur"] == "SignalementInvalide" and len(r.json()["details"]) == 3


def test_creer_puis_suivre(appel):
    r = appel("uc2-signalement-creer", VALIDE)
    assert r.status_code == 201, r.text
    cree = r.json()
    assert re.fullmatch(r"SIG-\d{8}-[0-9A-F]{6}", cree["numero"])
    assert cree["statut"] == "nouveau" and cree["service"] == "Direction de l'éclairage public"

    s = appel("uc2-signalement-suivre", {"numero": cree["numero"]})
    assert s.status_code == 200, s.text
    suivi = s.json()
    assert suivi["numero"] == cree["numero"] and suivi["arrondissement"] == 1 and suivi["statut"] == "nouveau"
    assert "adresse" not in suivi and "description" not in suivi, "le suivi ne doit rien exposer de sensible"


@pytest.mark.parametrize("numero, code", [
    ("SIG-20260101-ABCDEF", 404),
    ("'; drop", 400),
    ({"$ne": None}, 400),            # injection d'opérateur MongoDB
    (None, 400),
])
def test_suivre_numero_invalide_ou_inconnu(appel, numero, code):
    r = appel("uc2-signalement-suivre", {"numero": numero})
    assert r.status_code == code, r.text
