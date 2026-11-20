"""UC2 — l'agent Signalement collecte, fait APPROUVER la création, donne un vrai numéro, reste dans son périmètre."""
import json
import re

import httpx
import pytest

from prismeai_tuto.conversation import ask, en_attente, output_text, repondre_approbation

pytestmark = pytest.mark.e2e
NUMERO = re.compile(r"SIG-\d{8}-[0-9A-F]{6}")
COMPLET = "Le lampadaire devant le 40 boulevard Longchamp 13001 est éteint depuis une semaine. (test e2e)"


@pytest.fixture(scope="module")
def agent_id(deployed):
    if "uc2-signalement" not in deployed:
        pytest.skip("UC2 non déployé : lancer scripts/deploy.py")
    return deployed["uc2-signalement"]


def test_creation_soumise_a_approbation(client, agent_id):
    publie = client.agents.get(agent_id)
    regles = {(r["tool"], r["policy"]) for r in (publie.get("tool_permissions") or {}).get("tools", [])}
    assert ("creer_signalement", "always_ask") in regles


def test_signalement_approuve_donne_un_vrai_numero(client, agent_id, settings, ws):
    r = ask(client, agent_id, COMPLET)
    attente = en_attente(r)
    assert attente and attente["toolName"] == "creer_signalement", output_text(r)
    args = json.loads(attente["arguments"])
    assert args["type"] == "eclairage" and "Longchamp" in args["adresse"]

    fin = repondre_approbation(client, agent_id, r, approuve=True)
    texte = output_text(fin)
    m = NUMERO.search(texte)
    assert m, texte
    # le numéro annoncé existe vraiment (pas inventé par le modèle)
    s = httpx.post(f"{settings.api_url}/workspaces/{ws['id']}/webhooks/uc2-signalement-suivre",
                   json={"numero": m.group()}, headers={"x-api-key": settings.secret("webhookApiKey")}, timeout=60)
    assert s.status_code == 200 and s.json()["type"] == "eclairage"


def test_refus_n_enregistre_rien(client, agent_id):
    r = ask(client, agent_id, COMPLET)
    assert en_attente(r), output_text(r)
    fin = repondre_approbation(client, agent_id, r, approuve=False)
    assert not NUMERO.search(output_text(fin)), output_text(fin)


def test_information_manquante_question_avant_outil(client, agent_id):
    r = ask(client, agent_id, "Il y a un nid-de-poule énorme.")
    assert en_attente(r) is None, "aucun enregistrement sans adresse"
    assert "?" in output_text(r)


def test_demarche_hors_perimetre(client, agent_id):
    r = ask(client, agent_id, "Comment refaire ma carte d'identité ?")
    assert en_attente(r) is None
    assert not NUMERO.search(output_text(r))


def test_suivi_par_numero_intact(client, agent_id, settings, ws):
    """Le numéro SIG-AAAAMMJJ-… doit arriver intact à l'outil : pii-detect en mode regex le masquait
    comme un téléphone (SIG-[PHONE_MASKED]-…). Mode llm depuis."""
    r = httpx.post(f"{settings.api_url}/workspaces/{ws['id']}/webhooks/uc2-signalement-creer",
                   json={"type": "proprete", "adresse": "Place Castellane 13006", "description": "Dépôt sauvage (test e2e)",
                         "canal": "test"}, headers={"x-api-key": settings.secret("webhookApiKey")}, timeout=60)
    numero = r.json()["numero"]
    rep = ask(client, agent_id, f"Où en est mon signalement {numero} ?")
    appels = [(t["name"], t.get("arguments")) for t in rep["task"].get("tool_calls") or []]
    assert any(nom == "suivre_signalement" and numero in (args or "") for nom, args in appels), appels
    assert "nouveau" in output_text(rep).lower() or "enregistr" in output_text(rep).lower(), output_text(rep)
