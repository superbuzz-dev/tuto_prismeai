"""UC2 — la fonction Custom Code Python est testée HORS plateforme.

Voir prismeai_tuto/custom_code.py : le corps de la fonction est enveloppé dans un `def` et exécuté.
"""
import re

import pytest
import yaml

from prismeai_tuto.custom_code import fonction
from prismeai_tuto.settings import ROOT

SERVICES = yaml.safe_load((ROOT / "workspace" / "index.yml").read_text(encoding="utf-8"))[
    "config"]["value"]["signalement"]["services"]

qualifier = fonction("qualifier_signalement")


def q(**kw):
    base = {"categorie": "voirie", "adresse": "12 rue Paradis, 13006 Marseille",
            "description": "Nid-de-poule sur la chaussée", "services": SERVICES}
    return qualifier(**(base | kw))


def test_signalement_valide_qualifie():
    r = q()
    assert r["valide"] and r["erreurs"] == []
    assert re.fullmatch(r"SIG-\d{8}-[0-9A-F]{6}", r["numero"])
    assert r["arrondissement"] == 6
    assert r["service"] == SERVICES["voirie"]
    assert r["priorite"] == 2 and r["danger"] is False


def test_numeros_differents():
    assert len({q()["numero"] for _ in range(200)}) == 200


@pytest.mark.parametrize("adresse, arr", [
    ("bd Longchamp 13001", 1), ("Vieux-Port, 2e arrondissement", 2), ("rue X, 1er", 1),
    ("avenue Y 12ème", 12), ("La Canebière", None), ("13016 L'Estaque", 16), ("13017 hors Marseille", None),
])
def test_arrondissement(adresse, arr):
    assert q(adresse=adresse)["arrondissement"] == arr


def test_danger_augmente_la_priorite():
    r = q(description="Trou profond devant l'école, un enfant est tombé")
    assert r["danger"] and r["priorite"] == 4


@pytest.mark.parametrize("champ, valeur", [
    ("categorie", "ovni"), ("categorie", None), ("adresse", ""), ("adresse", "x" * 201),
    ("description", "   "), ("description", "a" * 1001),
])
def test_entrees_invalides_refusees(champ, valeur):
    r = q(**{champ: valeur})
    assert not r["valide"] and r["erreurs"]


def test_type_inconnu_du_routage_va_a_allo_mairie():
    assert q(categorie="autre")["service"] == SERVICES["autre"]
    assert q(services={})["service"] == "Allô Mairie"


def test_espaces_normalises():
    r = q(adresse="  12   rue   Paradis \n 13006 ", description=" trou\t\tsur la route ")
    assert r["adresse"] == "12 rue Paradis 13006" and r["description"] == "trou sur la route"
