"""M0 — Vérifier que le poste peut se connecter à Prisme.ai, étape par étape.

    python M0/tester_connexion.py

Quatre contrôles, du plus simple au plus complet ; le script s'arrête au premier échec
avec un message qui dit quoi corriger :
  1. fichier .env rempli (URL de l'API + jeton) ;
  2. réseau : l'API répond (DNS, proxy, VPN) ;
  3. authentification : le jeton est accepté (GET /me) ;
  4. SDK Python : la liste des agents se charge.
"""
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

ENV = Path(__file__).resolve().parent.parent / ".env"


def ok(message: str) -> None:
    print(f"  [OK]    {message}")


def echec(message: str, conseil: str) -> None:
    print(f"  [ÉCHEC] {message}\n          → {conseil}")
    sys.exit(1)


print("Test de connexion à Prisme.ai\n")

# 1. Fichier .env
if not ENV.exists():
    echec(f"{ENV} introuvable", "cp .env.example .env, puis le remplir")
load_dotenv(ENV)
url = os.environ.get("PRISMEAI_API_URL", "").strip().rstrip("/")
jeton = os.environ.get("PRISMEAI_ACCESS_TOKEN", "").strip()
if not url or not jeton:
    echec("PRISMEAI_API_URL ou PRISMEAI_ACCESS_TOKEN vide dans .env",
          "URL de l'API (…/v2) et jeton : studio › Paramètres › Jetons d'accès")
if not url.endswith("/v2"):
    echec(f"URL inattendue : {url}", "l'URL de l'API se termine par /v2 (ex. https://api.prisme-dev.alten.ai/v2)")
ok(f".env lu, API = {url}")

# 2. Réseau
api = httpx.Client(base_url=url, timeout=20, headers={"Authorization": f"Bearer {jeton}"})
try:
    r = api.get("/me")
except httpx.ConnectError as e:
    echec(f"serveur injoignable ({e})", "vérifier l'URL, le VPN / proxy d'entreprise (HTTPS_PROXY)")
except httpx.TimeoutException:
    echec("pas de réponse en 20 s", "réseau lent ou filtré : VPN, proxy, pare-feu")
if r.status_code >= 500:
    echec(f"l'API répond {r.status_code} (erreur serveur)", "plateforme indisponible : réessayer plus tard")
ok(f"API joignable (HTTP {r.status_code})")

# 3. Authentification
if r.status_code in (401, 403):
    echec(f"jeton refusé (HTTP {r.status_code})", "jeton expiré ou mal copié : en recréer un dans le studio")
if r.status_code != 200:
    echec(f"réponse inattendue de /me : HTTP {r.status_code} {r.text[:200]}", "vérifier l'URL de l'API")
moi = r.json()
ok(f"jeton accepté : connecté en tant que {moi.get('email') or moi.get('firstName') or moi.get('id')}")

# 4. SDK Python
try:
    from prismeai import PrismeAI
except ImportError:
    echec("SDK Python absent", "activer le venv du projet puis : pip install -e .")
try:
    agents = list(PrismeAI(bearer_token=jeton, base_url=url).agents.list())
except Exception as e:  # noqa: BLE001 — message clair quelle que soit l'erreur
    echec(f"appel SDK refusé : {e}", "vérifier que le produit Agents est ouvert à ce compte")
ok(f"SDK opérationnel : {len(agents)} agent(s) visible(s)")

print("\nPoste prêt pour la formation.")
