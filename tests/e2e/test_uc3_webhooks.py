"""UC3 — webhooks internes du back-office : clé distincte, cycle de vie, audit, priorisation (M15)."""
import httpx
import pytest

pytestmark = pytest.mark.e2e
DANGER = {"type": "voirie", "adresse": "12 bd Baille 6e", "description": "Trou profond devant l'école (test e2e UC3)",
          "canal": "test"}


@pytest.fixture(scope="module")
def appel(settings, ws):
    base = f"{settings.api_url}/workspaces/{ws['id']}/webhooks"

    def _appel(slug, body, cle: str | None = settings.secret("backofficeApiKey")):
        return httpx.post(f"{base}/{slug}", json=body, headers={"x-api-key": cle} if cle else {}, timeout=120)
    return _appel


@pytest.fixture
def signalement(settings, appel):
    """Un signalement neuf, créé par le webhook PUBLIC de l'UC2 (clé UC2)."""
    r = appel("uc2-signalement-creer", DANGER, cle=settings.secret("webhookApiKey"))
    assert r.status_code == 201, r.text
    return r.json()["numero"]


SLUGS = ["uc3-signalements-lister", "uc3-signalement-consulter", "uc3-statut-changer", "uc3-priorisation"]


@pytest.mark.parametrize("slug", SLUGS)
def test_cle_publique_ne_donne_pas_acces(settings, appel, slug):
    assert appel(slug, {}, cle=None).status_code == 401
    assert appel(slug, {}, cle=settings.secret("webhookApiKey")).status_code == 401   # clé UC2 ≠ clé UC3


@pytest.mark.parametrize("filtre", [{"type": "ovni"}, {"statut": "x"}, {"arrondissement": 17},
                                    {"type": {"$ne": None}}])
def test_lister_filtres_en_liste_blanche(appel, filtre):
    assert appel("uc3-signalements-lister", filtre).status_code == 400


def test_lister_file_de_travail(appel, signalement):
    r = appel("uc3-signalements-lister", {"type": "voirie", "arrondissement": 6, "limite": 50})
    assert r.status_code == 200, r.text
    liste = r.json()["signalements"]
    assert liste and all(s["type"] == "voirie" and s["arrondissement"] == 6 for s in liste)
    assert all(s["statut"] in ("nouveau", "en_cours") for s in liste)
    assert [s["priorite"] for s in liste] == sorted((s["priorite"] for s in liste), reverse=True)
    retards = appel("uc3-signalements-lister", {"enRetard": True, "limite": 5}).json()["signalements"]
    assert retards and all(s["statut"] in ("nouveau", "en_cours") for s in retards)


def test_cycle_de_vie_et_audit(appel, signalement):
    def changer(statut, commentaire="Intervention planifiée (test)"):
        return appel("uc3-statut-changer", {"numero": signalement, "statut": statut, "commentaire": commentaire})

    assert changer("resolu").status_code == 409                       # nouveau → resolu : on saute une étape
    assert changer("en_cours", commentaire="x").status_code == 400     # commentaire trop court
    r = changer("en_cours")
    assert r.status_code == 200, r.text
    assert (r.json()["de"], r.json()["vers"]) == ("nouveau", "en_cours")
    assert changer("resolu", "Trou rebouché (test)").status_code == 200
    r = changer("rejete", "Trop tard")
    assert r.status_code == 409 and r.json()["statutActuel"] == "resolu"  # clos = clos

    fiche = appel("uc3-signalement-consulter", {"numero": signalement}).json()
    assert fiche["signalement"]["statut"] == "resolu" and fiche["signalement"]["adresse"]
    assert [(h["de"], h["vers"]) for h in fiche["historique"]] == [("nouveau", "en_cours"), ("en_cours", "resolu")]
    assert all(h["correlationId"] for h in fiche["historique"])


def test_consulter_inconnu_et_invalide(appel):
    assert appel("uc3-signalement-consulter", {"numero": "SIG-20000101-ABCDEF"}).status_code == 404
    assert appel("uc3-signalement-consulter", {"numero": {"$ne": None}}).status_code == 400


def test_priorisation_ecrit_et_trace(appel, signalement):
    r = appel("uc3-priorisation", {"numeros": [signalement, "SIG-20000101-ABCDEF"]})
    assert r.status_code == 200, r.text
    corps = r.json()
    assert corps["correlationId"] and corps["traites"] == 2
    p, inconnu = corps["resultats"]
    assert inconnu["erreur"] == "Introuvable"
    assert p["niveau"] == "P1" and p["score"] >= 70                    # voirie + danger
    assert p["adresseNormalisee"] == "12 boulevard Baille, 13006 Marseille"
    fiche = appel("uc3-signalement-consulter", {"numero": signalement}).json()["signalement"]
    assert fiche["niveauPriorite"] == "P1" and fiche["priorisationId"] == corps["correlationId"]
    assert appel("uc3-priorisation", {"numeros": []}).status_code == 400
