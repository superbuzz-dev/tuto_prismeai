import pytest

from prismeai_tuto.templating import TemplateError, render

CTX = {"models": {"defaut": "claude-sonnet-5-5"}, "webhooks": "https://api/v2/workspaces/abc/webhooks", "n": 3}


def test_remplace_dans_une_chaine():
    assert render("{{ webhooks }}/uc2-signalement-creer", CTX) == "https://api/v2/workspaces/abc/webhooks/uc2-signalement-creer"


def test_cle_imbriquee_et_recursif():
    assert render({"model": "{{ models.defaut }}", "l": ["{{webhooks}}"]}, CTX) == {
        "model": "claude-sonnet-5-5", "l": ["https://api/v2/workspaces/abc/webhooks"]}


def test_valeur_seule_garde_son_type():
    assert render("{{ n }}", CTX) == 3


def test_variables_plateforme_intactes():
    # ${date} est une variable des instructions d'agent : ne doit pas être touchée
    assert render("Nous sommes le ${date}", CTX) == "Nous sommes le ${date}"


def test_cle_inconnue_echoue():
    with pytest.raises(TemplateError):
        render("{{ inconnu }}", CTX)
