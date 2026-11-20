"""M10 — Premier script : connexion, workspaces, agents, gestion propre des erreurs.

    python scripts/m10_connexion.py

1. le token est lu dans l'environnement (.env), jamais écrit dans le code ;
2. GET /v2/workspaces en REST brut (httpx) : on retrouve « Marseille - Services » ;
3. liste des agents avec le SDK officiel ;
4. chaque type d'erreur donne un message actionnable.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx  # noqa: E402
from prismeai import AuthenticationError, NotFoundError, PermissionDeniedError  # noqa: E402

from prismeai_tuto import workspace  # noqa: E402
from prismeai_tuto.client import ApiError, Rest, sdk  # noqa: E402
from prismeai_tuto.settings import load  # noqa: E402


def main():
    s = load()                                   # ① .env + config/<env>.yml
    print(f"API : {s.api_url}")

    rest = Rest(s)                               # ② REST brut
    ws = workspace.find(rest, s.conf["workspace"]["name"])
    print(f"Workspace : {ws['name']} ({ws['id']})" if ws else "Workspace pas encore déployé (scripts/deploy.py)")

    client = sdk(s)                              # ③ SDK officiel
    mes_agents = list(client.agents.list())
    print(f"{len(mes_agents)} agents visibles :")
    for a in mes_agents:
        print(f"  {a.get('status', '?'):9} {a['name']}")
    print("Connexion OK")


if __name__ == "__main__":
    try:
        main()
    except AuthenticationError as e:
        sys.exit(f"Token refusé (expiré, révoqué ou créé sur une autre instance) : {e}")
    except PermissionDeniedError as e:
        sys.exit(f"Droits insuffisants pour cette action : {e}")
    except NotFoundError as e:
        sys.exit(f"Ressource introuvable (Agent Factory activé sur cette instance ?) : {e}")
    except ApiError as e:
        if e.status == 401:
            sys.exit("Token refusé (401) : en créer un nouveau dans Settings → Access Tokens")
        sys.exit(f"Erreur API : {e}")
    except httpx.ConnectError:
        sys.exit("Plateforme injoignable : vérifier PRISMEAI_API_URL et le réseau (VPN ?)")
