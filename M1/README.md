# M1 — Créer un workspace (0,5 h)

2 workspaces de base **vides**, qui contiendront tous les objets de M2 à M8 : « Formation Prisme.ai »
(créé en console, modèle « Vide ») et « Formation Prisme.ai_code » (créé par script). Le suffixe `_code`
marque ce qui est créé par programme. Les modèles de départ de la console (Serveur MCP, API & webhooks,
Automatisation, App web, Agent) ne sont pas utilisés : chaque brique arrive avec son module.

- **A / Console** : créer le workspace, inviter les membres, faire le tour.
- **B / Code IDE** : lister ses workspaces (API REST), créer la version `_code`, mettre l'identifiant
  dans `.env` (`WORKSPACE_ID`).

Livrable : le workspace créé et son identifiant lu depuis l'IDE.

Guide pas à pas : [guide.md](guide.md).

## Code

```bash
python M1/workspace_base.py                # version la plus courte : crée « …_code » (vide) s'il n'existe pas
python M1/workspace.py                     # liste ses workspaces, repère les deux
python M1/workspace.py --creer --ecrire    # crée « …_code » et écrit WORKSPACE_ID dans .env
python M1/workspace.py --ecrire            # WORKSPACE_ID = le workspace console
python M1/workspace.py --supprimer         # supprime « …_code » (confirmation demandée)
```
