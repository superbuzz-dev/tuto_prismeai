# M1 — Créer un workspace (0,5 h)

2 workspaces, qui contiendront tous les objets de M2 à M7 : « Formation Prisme.ai » (créé en console)
et « Formation Prisme.ai_code » (créé par script). Le suffixe `_code` marque ce qui est créé par programme.

- **A / Console** : créer le workspace, inviter les membres, faire le tour.
- **B / Code IDE** : lister ses workspaces (API REST), créer la version `_code`, mettre l'identifiant
  dans `.env` (`WORKSPACE_ID`).

Livrable : le workspace créé et son identifiant lu depuis l'IDE.

Guide pas à pas : [guide.md](guide.md).

## Code

```bash
python M1/workspace.py                     # liste ses workspaces, repère les deux
python M1/workspace.py --creer --ecrire    # crée « …_code » et écrit WORKSPACE_ID dans .env
python M1/workspace.py --ecrire            # WORKSPACE_ID = le workspace console
python M1/workspace.py --supprimer         # supprime « …_code » (confirmation demandée)
```
