"""Réglages : connexion (.env) + environnement (config/<env>.yml).

    from prismeai_tuto.settings import load
    s = load()            # TUTO_ENV ou « dev »
    s.api_url, s.token, s.conf["workspace"]["name"]
"""
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Settings:
    env: str
    api_url: str          # se termine par /v2, sans « / » final
    token: str
    conf: dict = field(repr=False)

    def secret(self, name: str) -> str | None:
        """Valeur d'un secret du workspace : variable SECRET_<NOM_EN_MAJUSCULES> (webhookSigningKey -> SECRET_WEBHOOK_SIGNING_KEY)."""
        return os.environ.get(secret_env_var(name)) or None


def secret_env_var(name: str) -> str:
    snake = "".join("_" + c if c.isupper() else c for c in name).upper()
    return "SECRET_" + snake.lstrip("_")


def load(env: str | None = None) -> Settings:
    load_dotenv(ROOT / ".env")
    env = env or os.environ.get("TUTO_ENV", "dev")
    conf_file = ROOT / "config" / f"{env}.yml"
    if not conf_file.exists():
        sys.exit(f"Environnement inconnu : {conf_file} introuvable")
    manquants = [v for v in ("PRISMEAI_API_URL", "PRISMEAI_ACCESS_TOKEN") if not os.environ.get(v)]
    if manquants:
        sys.exit(f"Variables manquantes dans .env : {', '.join(manquants)} (voir .env.example)")
    api_url = os.environ["PRISMEAI_API_URL"].rstrip("/")
    if not api_url.endswith("/v2"):
        sys.exit(f"PRISMEAI_API_URL doit se terminer par /v2 (reçu : {api_url})")
    return Settings(env=env, api_url=api_url, token=os.environ["PRISMEAI_ACCESS_TOKEN"],
                    conf=yaml.safe_load(conf_file.read_text(encoding="utf-8")))
