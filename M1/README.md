# M1 — Créer un workspace (0,5 h)

1 workspace « Formation Prisme.ai », qui contiendra tous les objets de M2 à M7.

- **A / Console** : créer le workspace, inviter les membres, faire le tour.
- **B / Code IDE** : lister ses workspaces par le SDK, mettre l'identifiant dans `.env` (`WORKSPACE_ID`).

Livrable : le workspace créé et son identifiant lu depuis l'IDE.

## Code

```bash
python M1/workspace.py            # liste ses workspaces, repère « Formation Prisme.ai »
python M1/workspace.py --ecrire   # écrit WORKSPACE_ID dans .env
```
