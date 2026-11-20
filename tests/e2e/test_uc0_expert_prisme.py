"""UC0 — Expert Prisme.ai : répond aux FAQ, cite la documentation officielle, n'invente pas de lien."""
import re

import pytest

from prismeai_tuto.conversation import ask, output_text

pytestmark = pytest.mark.e2e

LIEN = re.compile(r"https?://[^\s)\]>*]+")


@pytest.fixture(scope="module")
def agent_id(deployed):
    if "uc0-expert-prisme" not in deployed:
        pytest.skip("UC0 non déployé")
    return deployed["uc0-expert-prisme"]


@pytest.fixture(scope="module")
def liens_autorises():
    from prismeai_tuto.settings import ROOT
    md = (ROOT / "ucs/uc0-expert-prisme/agent/AGENT.md").read_text(encoding="utf-8")
    return {u.rstrip(".,") for u in LIEN.findall(md)}


@pytest.mark.parametrize("question", [
    "Quelle est la différence entre le profil simple et agent_light ?",
    "Mon agent ne trouve rien dans ma base de connaissances, que vérifier ?",
])
def test_repond_et_cite_la_doc(client, agent_id, liens_autorises, question):
    texte = output_text(ask(client, agent_id, question))
    liens = {u.rstrip(".,") for u in LIEN.findall(texte)}
    assert liens, f"aucun lien dans la réponse :\n{texte}"
    inventes = liens - liens_autorises
    assert not inventes, f"liens hors de la liste autorisée : {inventes}"
