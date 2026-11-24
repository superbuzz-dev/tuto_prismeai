# M5 — Agent simple + Collection (serveur MCP) (2 h)

1 collection du produit Collections (« équipements municipaux » : nom, type, arrondissement, adresse, horaires) ;
1 agent simple relié à son serveur MCP. Il lit librement ; chaque écriture attend une **validation humaine**.

| Créé par | Collection | Agent |
|---|---|---|
| console | `M5_Équipements municipaux` | `M5_Équipements` |
| script | `M5_Équipements municipaux_code` | `M5_Équipements_code` |
| variante `tech2/` | `M5_Équipements municipaux_yml` | `M5_Équipements_yml` |

- **A / Console** : créer la collection, importer `donnees/equipements.csv`, URL MCP + clé API (lecture seule,
  puis écriture), Custom MCP Server, validation des outils d'écriture : approuver, puis refuser une écriture.
- **B / Code IDE** : lire/écrire par l'API REST, appeler le serveur MCP en direct (`tools/list`, `tools/call`),
  puis créer l'agent : noms des outils d'écriture → validation humaine.

Livrable : un agent qui lit librement et n'écrit dans la collection qu'après validation humaine.

**Validation humaine** : `tool_permissions`, politique `always_ask` sur `equipements__data_insert`, `…_update`,
`…_upsert`, `…_delete`. La tâche passe à l'état `input-required` ; on répond dans la même tâche par
`{approved: true|false, toolCallId}`. Le guardrail **Action Approval** du catalogue est accepté par l'API,
mais n'a pas été appliqué sur cette instance (testé avec les profils `simple` et `agent_full`).

## Code

Le SDK ne couvre pas Collections : `collection.py` et `mcp_direct.py` utilisent l'API REST (httpx), avec le même jeton.

| Fichier | Appels |
|---|---|
| `collection.py` | REST : `POST …/collections` (colonnes), `POST …/data` (CSV), `GET …/data`, `POST …/data/aggregate` ; `--ajouter` écrit une piscine de test |
| `mcp_direct.py` | JSON-RPC sur le serveur MCP de la collection : `initialize`, `tools/list`, `tools/call` |
| `creer_agent.py` | REST `POST …/api-keys` (clé de l'agent, droits read + write) ; SDK `agents.create`, `tools.create` (`type="mcp"`), `agents.update(tool_permissions=…)`, `agents.publish` ; une lecture, puis une écriture à valider (o/n) |

| Système | Commandes |
|---|---|
| Linux / macOS | `python M5/collection.py`, puis `python M5/mcp_direct.py`, puis `python M5/creer_agent.py` |
| Windows | `python M5\collection.py`, puis `python M5\mcp_direct.py`, puis `python M5\creer_agent.py` |

### Variante `tech2/` : tout le module décrit dans des fichiers

| Fichier | Rôle |
|---|---|
| `tech2/collection.yml` | la collection « M5_Équipements municipaux_yml » : colonnes et fichier CSV importé à la création |
| `tech2/agent.yml` | l'agent « M5_Équipements_yml », ses `tool_permissions` et son outil `mcp`, qui désigne la collection **par son nom** et les droits de sa clé (`cle: [read, write]`) |
| `tech2/AGENT.md` | le prompt |
| `tech2/deployer.py` | déploie la collection (créée + CSV importé), puis l'agent (créé ou **mis à jour**, clé API recréée, outil recréé), le publie et lui pose une question |

Pour changer le module : modifier un des fichiers, puis relancer
`python M5/tech2/deployer.py` (Windows : `python M5\tech2\deployer.py`).
La clé API est recréée à chaque déploiement : son secret n'est lisible qu'à la création.
Essai : passer `cle: [read]`, redéployer, demander un ajout → l'écriture est refusée par le serveur, même validée.
