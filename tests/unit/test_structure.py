"""Cohérence du dépôt, sans appel réseau : à lancer avant chaque déploiement (et en CI)."""
import re

import yaml

from prismeai_tuto import agents
from prismeai_tuto.settings import ROOT
from prismeai_tuto.workspace import load_definition

CONFIGS = sorted((ROOT / "config").glob("*.yml"))


def test_automations_slug_egal_nom_de_fichier():
    d = load_definition()          # lève ValueError sinon
    assert d.automations, "aucune automation dans workspace/automations"


def test_index_sans_secret_en_clair():
    texte = (ROOT / "workspace" / "index.yml").read_text(encoding="utf-8")
    for ligne in texte.splitlines():
        if re.search(r"(key|secret|token|password)\s*:", ligne, re.I) and not ligne.lstrip().startswith("#"):
            assert "{{secret." in ligne, f"valeur sensible en clair ? {ligne.strip()}"


def test_chaque_uc_configure_a_un_agent_complet():
    for conf_file in CONFIGS:
        conf = yaml.safe_load(conf_file.read_text(encoding="utf-8"))
        ctx = {"models": conf["models"], "webhooks": "https://x/webhooks", "workspace_id": "x", "api_url": "https://x/v2",
               "secrets": {nom: "x" for nom in conf.get("secrets", [])}, "collections": {"signalements": "x"}}
        for uc in conf["ucs"]:
            d = agents.load(ROOT / "ucs" / uc / "agent", ctx)    # rend aussi les {{ }} : clé inconnue = échec
            for champ in ("name", "description", "profile", "model", "instructions"):
                assert d.get(champ), f"{conf_file.name} / {uc} : champ {champ} manquant"


def test_noms_d_outils_valides():
    assert agents.tool_name("Marseille - Démarches usagers") == "marseille_demarches_usagers"


def test_pas_de_cle_booleenne_yaml():
    """YAML 1.1 lit on / off / yes / no comme des booléens : `on:` d'un repeat devient `true:`
    et la boucle ne s'exécute jamais, sans erreur. Écrire 'on': entre guillemets."""
    def cles(o, chemin=""):
        if isinstance(o, dict):
            for k, v in o.items():
                assert not isinstance(k, bool), f"clé booléenne {k!r} sous {chemin or '/'} (mettre la clé entre guillemets)"
                yield from cles(v, f"{chemin}/{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                yield from cles(v, f"{chemin}[{i}]")
        yield chemin
    d = load_definition()
    for auto in d.automations + d.imports:
        list(cles(auto, auto["slug"]))
