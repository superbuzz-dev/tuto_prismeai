# Tuto Prisme.ai — Services de la Ville de Marseille

Partie **code** de la formation « Prisme.ai pour développeurs » (plan v2.2) : cinq cas d'usage réunis
dans **un seul workspace**, « Marseille - Services », et livrés en solution déployable.

| UC | Agent | Public | État |
|---|---|---|:---:|
| UC0 | Expert Prisme.ai — FAQ, liens vers la doc officielle, sans RAG | Formation | ✅ |
| UC1 | Démarches usagers — RAG sur 8 documents officiels, sources citées, 5 garde-fous | Grand public | ✅ |
| UC2 | Signalement citoyen — webhooks protégés, Custom Code Python, événements, relance planifiée, approbation humaine, données A/B | Grand public | ✅ |
| UC3 | Back-office voirie — file de travail, statut avec approbation, audit, priorisation Custom Code, analyse MCP, accès restreint | Agents municipaux | ✅ |
| UC4 | Allô Mairie — orchestrateur UC1 + UC2 | Grand public | à venir |

## Démarrage

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # + ".[rag,mcp]" pour UC1 et les clients MCP
cp .env.example .env               # URL de l'API (finit par /v2), token, secrets
python scripts/m10_connexion.py    # test de connexion
python scripts/deploy.py --dry-run # simulation
python ucs/uc1-demarches/pipeline/ingest.py --envoyer   # UC1 : base de connaissances (avant deploy)
python ucs/uc2-signalement/donnees/generer_csv.py       # UC2 : 2 000 signalements historiques fictifs
python ucs/uc2-signalement/variante_a/importer.py       #       … dans l'app Collection (après deploy)
python ucs/uc2-signalement/variante_b/importer.py       #       … dans le produit Collections
python ucs/uc3-backoffice/prioriser.py                  # UC3 : priorisation (Custom Code) de la file ouverte
python ucs/uc3-backoffice/tableau_de_bord.py            #       tableau de bord type / arrondissement / délai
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
ucs/<uc>/ucN.md      fiche de l'UC : composants, garde-fous, scripts, commandes de déploiement
ucs/uc1-demarches/rag/       sources.yml (registre : URL, date, sha256), raw/ (8 originaux), rag.yml,
                             data_model.yml, eval/questions.jsonl ; build/ régénérable (ignoré par git)
ucs/uc1-demarches/pipeline/  convert → chunk → enrich → build → upload → check (ingest.py), search, eval
ucs/uc2-signalement/         donnees/ (schéma commun, générateur CSV), variante_a/, variante_b/ (REST + MCP)
ucs/uc3-backoffice/          prioriser.py (M15, Custom Code), tableau_de_bord.py (A par webhook, B par MCP)
docs/                        choix-donnees-A-B.md : comparaison des deux variantes de données
scripts/             deploy.py + un script par module code (m10_…, m11_…)
tests/unit|e2e       hors ligne / contre la plateforme
```

## Règles du dépôt

- **Aucun secret dans git.** Les valeurs sont dans `.env` (`SECRET_<NOM>`), envoyées par `deploy.py`
  dans le coffre du workspace, et référencées en `{{secret.<nom>}}`.
- **Webhooks fermés par défaut** : clé `x-api-key` comparée à `{{config.webhookApiKey}}` (référence au
  coffre ; `{{secret.x}}` n'est pas résolu dans une condition), entrées validées avant tout enregistrement.
  **Une clé par public** : `webhookApiKey` (grand public, UC2) ≠ `backofficeApiKey` (interne, UC3).
- **Mémoire déclarée** (`memoire:` dans `agent.yml`) : jamais de mémoire long terme sur un agent grand public.
- **Aucun identifiant en dur.** Les `agent.yml` utilisent des gabarits : `{{ webhooks }}`, `{{ models.defaut }}`…
- **Automations à plat** : `workspace/automations/<slug>.yml`, le slug est le nom du fichier
  (sinon la plateforme l'ignore), préfixé par l'UC (`uc2-…`).
- **Agents, bases et collections retrouvés par id**, enregistré dans la config du workspace
  (`deployedAgents`, `knowledgeBases`, `collections`), jamais par leur nom : un homonyme créé à la main n'est jamais modifié.
- **Tout document du RAG est tracé** dans `sources.yml` (URL d'origine, date, sha256) :
  `convert.py` refuse un fichier inconnu ou modifié.
- **Le code fait foi** : les outils d'un agent sont ceux de son `agent.yml` ; un outil ajouté
  dans la console est retiré au déploiement suivant.
