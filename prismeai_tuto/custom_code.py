"""Exécuter HORS plateforme une fonction Custom Code Python du workspace (tests unitaires).

Le champ `code` de workspace/imports/Custom Code.yml est le corps d'une fonction : on l'enveloppe
dans un `def` avec les paramètres déclarés, comme le fait la plateforme.
"""
import textwrap

import yaml

from .settings import ROOT

FICHIER = ROOT / "workspace" / "imports" / "Custom Code.yml"


def fonction(nom: str):
    f = yaml.safe_load(FICHIER.read_text(encoding="utf-8"))["config"]["functions"][nom]
    assert f["language"] == "python"
    source = f"def {nom}({', '.join(f['parameters'])}):\n" + textwrap.indent(f["code"], "    ")
    espace = {}
    exec(compile(source, f"Custom Code/{nom}", "exec"), espace)   # noqa: S102 — code du dépôt
    return espace[nom]
