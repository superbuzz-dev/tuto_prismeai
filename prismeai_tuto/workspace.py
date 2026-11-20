"""Le workspace « Marseille - Services » : lecture du dossier workspace/ (format DSUL) et synchronisation.

Dossier workspace/ :
    index.yml            description + config.value (jamais de valeur secrète : {{secret.x}} seulement)
    imports/<Nom>.yml    une app installée par fichier (appSlug, slug, config)
    automations/<slug>.yml   À PLAT : le slug DOIT être le nom du fichier (sinon la plateforme l'ignore à l'import)

Règles de synchronisation (relançable sans doublon) :
- workspace retrouvé par son nom (config/<env>.yml), sinon créé ;
- apps et automations : mise à jour si le slug existe, sinon création ; rien n'est jamais supprimé ;
- config.value : PATCH /config REMPLACE toute la valeur → on relit, on fusionne, on réécrit ;
- secrets : PATCH /security/secrets, valeurs lues dans l'environnement (SECRET_...).
"""
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .client import Rest
from .settings import ROOT

WS_DIR = ROOT / "workspace"


@dataclass
class Definition:
    index: dict
    imports: list[dict] = field(default_factory=list)
    automations: list[dict] = field(default_factory=list)


def _yaml(p: Path) -> dict:
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def load_definition(ws_dir: Path = WS_DIR) -> Definition:
    """Lit workspace/ et vérifie la règle slug = nom de fichier."""
    autos = []
    for f in sorted((ws_dir / "automations").glob("*.yml")):
        auto = _yaml(f)
        if auto.get("slug") != f.stem:
            raise ValueError(f"{f.name} : slug « {auto.get('slug')} » ≠ nom du fichier « {f.stem} »")
        autos.append(auto)
    imports = [_yaml(f) for f in sorted((ws_dir / "imports").glob("*.yml"))]
    return Definition(index=_yaml(ws_dir / "index.yml"), imports=imports, automations=autos)


def find(rest: Rest, name: str) -> dict | None:
    return next((w for w in rest.get("/workspaces", params={"limit": 500}) if w["name"] == name), None)


def ensure(rest: Rest, name: str, description: str, dry_run=False) -> tuple[dict | None, bool]:
    """Renvoie (workspace, créé ?). En simulation, un workspace absent n'est pas créé (None)."""
    ws = find(rest, name)
    if ws or dry_run:
        return ws, False
    return rest.post("/workspaces", json={"name": name, "description": description}), True


def webhooks_url(rest: Rest, ws_id: str) -> str:
    return f"{rest.base_url}/workspaces/{ws_id}/webhooks"


def get_config(rest: Rest, ws_id: str) -> dict:
    return (rest.get(f"/workspaces/{ws_id}/config") or {}).get("value") or {}


def merge_config(rest: Rest, ws_id: str, patch: dict) -> dict:
    """Fusionne `patch` (1er niveau, et 2e niveau pour les dict) dans config.value."""
    value = get_config(rest, ws_id)
    for k, v in patch.items():
        value[k] = {**value[k], **v} if isinstance(v, dict) and isinstance(value.get(k), dict) else v
    return rest.patch(f"/workspaces/{ws_id}/config", json={"value": value})["value"]


def push(rest: Rest, ws_id: str, d: Definition, secrets: dict[str, str], dry_run=False, log=print):
    """Synchronise secrets, config, apps et automations. Renvoie la liste des actions."""
    base = f"/workspaces/{ws_id}"
    actions = []

    # 1. Secrets d'abord : la config et les automations y font référence
    if secrets:
        actions.append(("secrets", ", ".join(sorted(secrets))))
        if not dry_run:
            rest.patch(f"{base}/security/secrets", json={k: {"value": v} for k, v in secrets.items()})

    # 2. config.value déclarée dans index.yml (fusionnée avec l'existant : ids déployés, etc.)
    value = (d.index.get("config") or {}).get("value") or {}
    if value:
        actions.append(("config", ", ".join(value)))
        if not dry_run:
            merge_config(rest, ws_id, value)

    # 3. Apps (imports)
    for imp in d.imports:
        existe = rest.get(f"{base}/apps/{imp['slug']}", ok_404=True) is not None
        actions.append(("app " + ("maj" if existe else "installée"), f"{imp['slug']} ({imp['appSlug']})"))
        if not dry_run:
            if existe:
                rest.patch(f"{base}/apps/{imp['slug']}", json=imp)
            else:
                rest.post(f"{base}/apps", json=imp)

    # 4. Automations
    for auto in d.automations:
        existe = rest.get(f"{base}/automations/{auto['slug']}", ok_404=True) is not None
        actions.append(("automation " + ("maj" if existe else "créée"), auto["slug"]))
        if not dry_run:
            if existe:
                rest.patch(f"{base}/automations/{auto['slug']}", json=auto)
            else:
                rest.post(f"{base}/automations", json=auto)

    for quoi, detail in actions:
        log(f"  {'(simulation) ' if dry_run else ''}{quoi} : {detail}")
    return actions
