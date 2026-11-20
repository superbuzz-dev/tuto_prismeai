"""UC3 (M15) — priorisation Custom Code, testée hors plateforme."""
from prismeai_tuto.custom_code import fonction

prioriser = fonction("prioriser_signalement")
JOUR = 86_400_000
MAINTENANT = 1_795_000_000_000


def p(**kw):
    base = dict(categorie="voirie", adresse="12 bd Baille, 13006 Marseille", description="Nid-de-poule",
                arrondissement=6, danger=False, creeLeTs=MAINTENANT, maintenantTs=MAINTENANT)
    return prioriser(**(base | kw))


def test_adresse_normalisee():
    assert p()["adresseNormalisee"] == "12 boulevard Baille, 13006 Marseille"
    assert p(adresse="3 av. du Prado 8e", arrondissement=0)["adresseNormalisee"] == "3 avenue du Prado, 13008 Marseille"
    assert p(adresse="place Castellane", arrondissement=0)["adresseNormalisee"] == "Place Castellane, Marseille"


def test_score_explique():
    r = p()
    assert (r["score"], r["niveau"], r["joursOuvert"]) == (30, "P3", 0)
    assert r["raisons"] == ["type voirie : +30"]


def test_danger_et_anciennete():
    r = p(danger=True, creeLeTs=MAINTENANT - 10 * JOUR)
    assert r["score"] == 30 + 40 + 20 and r["niveau"] == "P1"
    assert len(r["raisons"]) == 3


def test_anciennete_plafonnee_et_score_borne():
    assert p(creeLeTs=MAINTENANT - 400 * JOUR)["score"] == 30 + 30
    assert p(danger=True, creeLeTs=MAINTENANT - 400 * JOUR)["score"] == 100


def test_entrees_vides_sans_erreur():
    r = p(categorie="", adresse="", arrondissement=0, creeLeTs=0)
    assert r["niveau"] == "P3" and r["arrondissement"] is None
