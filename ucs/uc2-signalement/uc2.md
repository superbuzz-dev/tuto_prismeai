# UC2 — Signalement citoyen

Agent grand public qui enregistre un signalement sur l'espace public (voirie, éclairage, propreté,
mobilier) et en donne le suivi par numéro. Chaque création attend l'approbation de l'habitant. Les
traitements (validation, routage, notification, relance) sont dans le workspace, pas dans l'agent.

## Composants

| Brique | UC2 |
|---|---|
| Agent | « Marseille - Signalement citoyen », profil `agent_full` (seul profil grand public avec approbation d'action), température 0, publié |
| Prompt | `agent/AGENT.md` : urgence → 112 / 18 d'abord ; 3 informations (type, adresse, description), une question à la fois ; récapitulatif avant création ; jamais de données personnelles |
| Mémoire | section `memoire` : travail + session, **long terme coupée** (agent_full l'active par défaut ; un habitant donne des adresses) |
| RAG | aucun (les démarches relèvent de l'UC1) |
| Outils | 2 fonctions vers des webhooks, avec la clé en en-tête `x-api-key` : `creer_signalement` (**approbation demandée**, `always_ask`) et `suivre_signalement` |
| Données (A) | app Collection `Signalements` du workspace : table vivante, numéro unique, index |
| Données (B) | produit Collections, collection « signalements » (id dans `config.value.collections`), lue par son serveur MCP ; réservée à l'analyse interne (UC3) |
| Custom Code | fonction Python `qualifier_signalement` : valide, déduit l'arrondissement, la priorité (+2 si danger), le service, génère `SIG-AAAAMMJJ-XXXXXX` |
| Secret | `webhookApiKey` (coffre du workspace, lu via `config.webhookApiKey`) |

Choix A / B détaillé : `docs/choix-donnees-A-B.md`.

## Garde-fous

| Garde-fou | Moment | Réglage |
|---|---|---|
| `injection-detect` | entrée | sensibilité haute |
| `pii-detect` | entrée | **llm**, masquage : l'habitant n'a pas à donner son identité (le mode regex masquait les numéros `SIG-AAAAMMJJ-…` comme des téléphones) |
| `topic-guard` | entrée | sujets = signalements sur l'espace public ; hors sujet → réponse polie |
| `toxicity-check` | sortie | régénération |
| Approbation d'action | outil | `creer_signalement` : rien n'est écrit sans accord explicite |

## Automations (`workspace/automations/`)

| Automation | Déclencheur | Rôle |
|---|---|---|
| `uc2-signalement-creer` | webhook | clé vérifiée (401), Custom Code (400 si invalide), enregistrement, événement `signalement.cree` → 201 |
| `uc2-signalement-suivre` | webhook | clé, format du numéro (400), lecture → statut et service, sans adresse ni description (404 si inconnu) |
| `uc2-signalement-enregistrer` / `-lire` | interne | seule couche qui touche la table `Signalements` |
| `uc2-on-signalement-cree` | événement `signalement.cree` | notifie le service, alerte si danger, date la notification |
| `uc2-relance-retards` | planifiée, 7 h chaque jour | relance les signalements « nouveau » de plus de 7 jours |
| `uc2a-signalements-importer` | webhook | import par lots (1 à 500 lignes) dans l'app Collection |
| `uc2a-signalements-stats` | webhook | agrégats sur une liste blanche de champs |

## Scripts

| Script | Rôle |
|---|---|
| `donnees/schema.yml` | colonnes communes aux deux variantes, types et statuts |
| `donnees/generer_csv.py` | 2 000 signalements historiques fictifs, reproductibles (graine fixe) |
| `variante_a/importer.py` | envoie le CSV dans l'app Collection via le webhook d'import ; relançable sans doublon |
| `variante_b/importer.py` | crée ou retrouve la collection, importe par lots de 100 ; `--forcer` recrée |
| `variante_b/interroger_mcp.py` | exemples de questions au serveur MCP de Collections (comptage, agrégat, requête) |

## Déployer et tester

Prérequis : `SECRET_WEBHOOK_API_KEY` dans `.env` (poussé dans le coffre par le déploiement).

```bash
python scripts/deploy.py --uc uc2-signalement            # workspace (automations, Custom Code, table), secret, agent
python ucs/uc2-signalement/donnees/generer_csv.py         # → donnees/build/historique.csv
python ucs/uc2-signalement/variante_a/importer.py         # variante A (après le déploiement)
python ucs/uc2-signalement/variante_b/importer.py         # variante B
python ucs/uc2-signalement/variante_b/interroger_mcp.py   # interroger via MCP
pytest tests/unit/test_uc2_custom_code.py tests/e2e/test_uc2_*.py
```

Les tests e2e couvrent : webhooks (401 / 400 / 201 / 404, tentative d'injection), approbation
acceptée et refusée, information manquante, hors sujet, suivi par numéro via l'agent, mêmes chiffres en A et en B.

## Reste à faire

- Envoi d'une photo avec réponse en continu (M12).
- Priorisation en Custom Code (M15) : faite dans l'UC3 (`ucs/uc3-backoffice/uc3.md`).
