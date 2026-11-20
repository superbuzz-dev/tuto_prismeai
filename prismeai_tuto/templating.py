"""Remplace les {{ cle.sous_cle }} des définitions d'agents par les valeurs de l'environnement.

Plus aucun identifiant en dur : une URL de webhook s'écrit
    url: "{{ webhooks }}/uc2-signalement-creer"
et devient https://<api>/v2/workspaces/<id>/webhooks/uc2-signalement-creer au déploiement.

Seules les chaînes du YAML sont traitées, pas AGENT.md (où ${date} etc. sont des variables de la plateforme).
Une clé inconnue est une erreur : mieux vaut échouer au déploiement qu'envoyer « {{ webhooks }} » à un agent.
"""
import re

MOTIF = re.compile(r"\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}")


class TemplateError(KeyError):
    pass


def _lookup(ctx: dict, cle: str):
    val = ctx
    for part in cle.split("."):
        if not isinstance(val, dict) or part not in val:
            raise TemplateError(f"Valeur inconnue dans le gabarit : {{{{ {cle} }}}}")
        val = val[part]
    return val


def render(obj, ctx: dict):
    """Rend récursivement dict / list / str. Une chaîne réduite à un seul {{ x }} garde le type de x."""
    if isinstance(obj, dict):
        return {k: render(v, ctx) for k, v in obj.items()}
    if isinstance(obj, list):
        return [render(v, ctx) for v in obj]
    if isinstance(obj, str):
        seul = MOTIF.fullmatch(obj.strip())
        if seul:
            return _lookup(ctx, seul.group(1))
        return MOTIF.sub(lambda m: str(_lookup(ctx, m.group(1))), obj)
    return obj
