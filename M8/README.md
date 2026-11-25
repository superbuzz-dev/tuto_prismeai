# M8 — Automatisation (webhook) (2,5 h)

curl ou page HTML → automatisation (webhook) → agent simple publié → source(s) → réponse JSON.
Sources au choix : collection Collections (MCP), collection app store, RAG Ville de Marseille.

- **A / Console** : créer l'automatisation (webhook), appeler l'agent (sendMessage), tester en curl puis en HTML.
- **B / Code IDE** : appeler l'automatisation (webhook) depuis Python, gérer les erreurs ; changer de source sans toucher à l'appelant.

Livrable : une question posée en curl et en HTML qui revient avec la bonne réponse.

Le module est indépendant : sa base `M8_rag_vdm_code` (les 8 documents de `M3/documents`) et son agent publié
`M8_Démarches_code` ; webhook `M8_demander_code`.

## Code

| Fichier | Rôle |
|---|---|
| `creer_agent.py` | la base et l'agent publié `M8_Démarches_code` |
| `automatisation/demander.yml` | l'automatisation (webhook) en DSUL : question → agent → JSON ; 400 si question manquante, 502 si l'agent échoue |
| `creer_webhook.py` | clé API de l'agent → secret du workspace, puis pousse l'automatisation ; `creer_webhook.py "<nom d'agent>"` = autre source |
| `appeler.py` | appel Python, sans jeton, avec gestion des erreurs (`--yml` : le webhook de tech2) |
| `requetes.http`, `page.html` | appel depuis l'IDE et depuis un navigateur (remplacer `WORKSPACE_ID`) |

```bash
python M8/creer_agent.py
python M8/creer_webhook.py
python M8/appeler.py "Comment inscrire mon enfant à la cantine ?"
python M8/creer_webhook.py "M5_Équipements_code"      # même appelant, autre agent (voir piège 3)
```

## Variante tech2 : le module décrit dans des fichiers

| Fichier | Rôle |
|---|---|
| `tech2/rag.yml` | la base `M8_rag_vdm_yml` |
| `tech2/agent.yml` + `tech2/AGENT.md` | l'agent `M8_Démarches_yml` (réglages + prompt) |
| `tech2/webhook.yml` | le webhook `M8_demander_yml` : quel agent, quel secret, quel DSUL (celui de `automatisation/`) |
| `tech2/deployer.py` | déploie base → agent → webhook ; relançable |

```bash
python M8/tech2/deployer.py
python M8/appeler.py --yml "Quels documents faut-il pour une carte d'identité ?"
```

## Pièges (constatés sur l'instance Alten, 2026-11-25)

1. **`forwardWorkspaceAuth` transmet le jeton de l'APPELANT**, pas une identité du workspace : appelé sans jeton
   (curl, page HTML), le webhook reçoit 401 de l'agent. Solution : une clé API de l'agent
   (`POST …/agent-factory/webhooks/v1/agents/{id}/api-keys`, `permissions: ["agents:read"]`, `slug` requis),
   envoyée dans l'en-tête **`x-prismeai-api-key`** (`Authorization: Bearer` refusé).
2. **`{{secret.X}}` n'est pas résolu dans les en-têtes d'un `fetch`** : passer par la config du workspace
   (`config.X = '{{secret.X}}'`, lu `{{config.X}}`). `PATCH /config` remplace toute la config : relire, ajouter, réécrire.
3. **Avec une clé API d'agent, les outils MCP ne sont pas trouvés** (« outil non trouvé ou non configuré ») alors que
   `file_search` marche : l'agent M5 (collection via MCP) répond bien avec un jeton personnel, pas via ce webhook.
4. Le webhook est **public** : quiconque a l'URL interroge l'agent. La clé est limitée à cet agent, en lecture.
