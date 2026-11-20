# Tuto Prisme.ai — Services de la Ville de Marseille

Partie **code** de la formation « Prisme.ai pour développeurs » (plan v2.2) : cinq cas d'usage réunis
dans **un seul workspace**, « Marseille - Services », et livrés en solution déployable.

| UC | Agent | Public | État |
|---|---|---|:---:|
| UC0 | Expert Prisme.ai — FAQ, liens vers la doc officielle, sans RAG | Formation | ✅ |
| UC1 | Démarches usagers — RAG sur 8 documents officiels | Grand public | à venir |
| UC2 | Signalement citoyen — automatisations, données en variantes A/B | Grand public | à venir |
| UC3 | Back-office voirie — statut des signalements, validation humaine | Agents municipaux | à venir |
| UC4 | Allô Mairie — orchestrateur UC1 + UC2 | Grand public | à venir |

## Démarrage

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # + ".[rag,mcp]" pour UC1 et les clients MCP
cp .env.example .env               # URL de l'API (finit par /v2), token, secrets
python scripts/m10_connexion.py    # test de connexion
python scripts/deploy.py --dry-run # simulation
python scripts/deploy.py           # déploiement (relançable sans doublon)
pytest -m "not e2e"                # tests hors ligne
pytest                             # + tests contre la plateforme
```

## Organisation

```
config/<env>.yml     réglages par environnement : nom du workspace, modèles, secrets, UCs déployés
prismeai_tuto/       bibliothèque commune (connexion, workspace, agents, conversation, gabarits)
workspace/           le workspace au format de la plateforme (index.yml, imports/, automations/)
ucs/<uc>/agent/      un agent par UC : agent.yml (réglages, outils, garde-fous) + AGENT.md (prompt)
scripts/             deploy.py + un script par module code (m10_…, m11_…)
tests/unit|e2e       hors ligne / contre la plateforme
```

## Règles du dépôt

- **Aucun secret dans git.** Les valeurs sont dans `.env` (`SECRET_<NOM>`), envoyées par `deploy.py`
  dans le coffre du workspace, et référencées en `{{secret.<nom>}}`.
- **Aucun identifiant en dur.** Les `agent.yml` utilisent des gabarits : `{{ webhooks }}`, `{{ models.defaut }}`…
- **Automations à plat** : `workspace/automations/<slug>.yml`, le slug est le nom du fichier
  (sinon la plateforme l'ignore), préfixé par l'UC (`uc2-…`).
- **Agents retrouvés par id**, enregistré dans la config du workspace (`deployedAgents`),
  jamais par leur nom : un agent homonyme créé à la main n'est jamais modifié.
- **Le code fait foi** : les outils d'un agent sont ceux de son `agent.yml` ; un outil ajouté
  dans la console est retiré au déploiement suivant.
