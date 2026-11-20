# UC3 — Back-office voirie

Agent **interne** des services de la Ville (voirie, éclairage, propreté, espace public) qui traitent
les signalements créés par les habitants (UC2). Il donne la file de travail, la fiche complète et son
historique, change les statuts **après approbation humaine**, et analyse l'historique par MCP.
Séparé de l'UC2 : l'agent grand public n'a ni ces données (adresse, description), ni ces droits, ni cette clé.

## Composants

| Brique | UC3 |
|---|---|
| Agent | « Marseille - Back-office voirie », profil `agent_full`, température 0, publié puis **`visibility: restricted`** (RBAC : seuls les accès accordés) |
| Prompt | `agent/AGENT.md` : file de travail, fiche, transitions de statut, commentaire obligatoire, récapitulatif avant approbation, historique en lecture seule |
| Mémoire | section `memoire` : travail + session + **long terme** (utilisateurs internes : il retient « je m'occupe du 6e ») |
| RAG | aucun |
| Outils function | `lister_signalements`, `consulter_signalement`, `changer_statut` (**approbation `always_ask`**), clé `backofficeApiKey` en en-tête |
| Outil MCP | `historique` : serveur MCP du produit Collections **limité à la collection d'analyse** (variante B, 2 000 signalements) |
| Données (A) | app Collection `Signalements` (table vivante, partagée avec l'UC2) + **`Historique`** : journal d'audit des statuts |
| Custom Code | `prioriser_signalement` (M15) : adresse normalisée, score 0-100, niveau P1/P2/P3, raisons |
| Secret | `backofficeApiKey`, distinct de la clé UC2 : une fuite de la clé publique n'ouvre pas le back-office |

## Garde-fous et approbations

| Contrôle | Moment | Réglage |
|---|---|---|
| `injection-detect` | entrée | sensibilité moyenne (utilisateurs internes) |
| `pii-detect` | entrée | **llm**, masquage e-mail / téléphone (le mode regex masque aussi les numéros `SIG-AAAAMMJJ-…`) |
| `topic-guard` | entrée | traitement et statistiques des signalements ; hors sujet → réponse polie |
| `toxicity-check` | sortie | `flag` (signaler, pas régénérer) |
| Approbation | outil | `changer_statut` et les 4 outils d'écriture du MCP (`historique__data_insert / update / upsert / delete`) : la plateforme ne filtre pas les outils d'un serveur MCP, on les bloque par approbation |

## Automations (`workspace/automations/`)

Toutes en webhook interne, fermées par défaut (clé `backofficeApiKey`, la clé UC2 donne 401).

| Automation | Rôle |
|---|---|
| `uc3-signalements-lister` | file de travail : filtres en liste blanche (type, arrondissement 1-16, statut, en retard), tri priorité puis ancienneté, 50 max |
| `uc3-signalement-consulter` | fiche complète + historique des statuts |
| `uc3-statut-changer` | transitions `nouveau → en_cours / rejete`, `en_cours → resolu / rejete` (sinon 409) ; commentaire 3-500 car. ; écrit le statut, une ligne `Historique` avec le correlationId, émet `signalement.statut.change` |
| `uc3-priorisation` | M15 : 1 à 100 numéros → Custom Code → score, niveau, adresse normalisée écrits dans la table ; renvoie le correlationId |

## Scripts

| Script | Rôle |
|---|---|
| `prioriser.py` | priorise la file ouverte (ou des numéros) depuis Python via `uc3-priorisation` ; affiche score, raisons, correlationId |
| `tableau_de_bord.py` | « aujourd'hui » (retards, table vivante A) + « historique » par type, arrondissement et ancienneté (B, par MCP) |

## Déployer et tester

Prérequis : `SECRET_BACKOFFICE_API_KEY` dans `.env` ; données UC2 importées (variante B pour l'outil MCP).

```bash
python scripts/deploy.py --uc uc3-backoffice     # workspace (automations, Custom Code, tables), secrets, agent
python ucs/uc3-backoffice/prioriser.py --type voirie --arrondissement 6
python ucs/uc3-backoffice/tableau_de_bord.py
pytest tests/unit/test_uc3_priorisation.py tests/e2e/test_uc3_*.py
```

Les tests e2e couvrent : clé UC2 refusée, filtres en liste blanche (dont `{"$ne": null}`), cycle de vie
(transition sautée 409, clos = clos), audit, priorisation tracée, statut inchangé avant approbation et
après refus, chiffre MCP identique à la variante A (14 voirie ouverts dans le 6e), historique intact
après une demande de suppression, visibilité `restricted`, mémoire long terme ici et coupée sur UC1 / UC2.

## Limites connues

- Accès `restricted` : vérifié côté configuration ; l'ouverture à un groupe d'agents (`access.grant`)
  n'est pas scriptée (pas de groupe ni de second compte sur l'instance de formation).
- Le changement de statut ne sait pas **qui** a approuvé : le webhook ne reçoit que la clé de l'agent
  (`canal: backoffice`). L'identité est dans la conversation (Activity, Insights).
- La collection d'analyse (B) est un instantané importé, pas la table vivante.
