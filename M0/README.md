# M0 — Configurer son poste (1 h)

Python 3.11+, venv, SDK Python, fichier `.env`, projet ouvert dans VS Code ou PyCharm.

- **A / Console** : se connecter au studio, repérer les produits, créer un jeton d'accès.
- **B / Code IDE** : premier script qui liste ses agents, point d'arrêt (debug).

Livrable : un script qui répond sans erreur depuis l'IDE.

Configuration pas à pas (VS Code, PyCharm) : [configuration.md](configuration.md).

## Code

```bash
python M0/tester_connexion.py   # vérifie .env, réseau, jeton, SDK
python M0/lister_agents.py      # premier script SDK + point d'arrêt
```
