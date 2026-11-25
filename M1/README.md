# M1 — Créer un workspace (0,5 h)

1 workspace « Formation Prisme.ai », qui contiendra tous les objets des modules M2 à M8.

- **A / Console** : créer le workspace (nom, description), inviter les membres et leur donner un rôle,
  faire le tour du workspace.
- **B / Code IDE** : retrouver son workspace depuis Python et ranger son identifiant dans le `.env`.

Livrable : le workspace créé et son identifiant lu depuis l'IDE.

## Code

Le SDK couvre Agent Factory (agents, conversations, outils…) et Storage (fichiers, bases) ; les workspaces
du Builder n'y sont pas : `lister_workspaces.py` appelle directement l'API REST (`GET /workspaces`), avec
le même jeton et la même URL, puis écrit `WORKSPACE_ID` dans le `.env` (`set_key`).

```bash
python M1/lister_workspaces.py                               # « Formation Prisme.ai »
python M1/lister_workspaces.py "Formation Prisme.ai_code"    # le workspace utilisé par ce dépôt
```

Dans le terminal, sans Python :

```bash
set -a; source .env; set +a
curl -s "${PRISMEAI_API_URL%/}/workspaces" -H "Authorization: Bearer $PRISMEAI_ACCESS_TOKEN"
```

Pièges : nom introuvable → vérifier majuscules et espaces ; `set_key` ajoute des guillemets simples
autour de la valeur, ce que `load_dotenv` lit sans problème ; `.env` jamais commité.
