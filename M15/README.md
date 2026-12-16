# M15 — Un agent qui verse ses documents dans la base de connaissances (hors plan)

L'utilisateur rédige un document avec l'agent. Quand le document est prêt, il dit « verse-le dans la base ».
L'agent envoie alors le texte à un webhook, qui l'ajoute à la base de connaissances (RAG). La plateforme se
charge ensuite de l'embedding.

```
 Utilisateur ──► Agent « M15_Rédacteur de documents_code » (Haiku)
                   │  rédige, affiche le brouillon, corrige…
                   │  « verse-le dans la base »
                   ▼
                 outil integrer_document (type function, politique always_ask)
                   │  ⏸ accord de l'utilisateur (il voit le titre et le texte qui partent)
                   ▼  POST {titre, fichier, contenu}   — au nom de l'utilisateur du chat
                 webhook M15_integrer_document_code (workspace WORKSPACE_ID)
                   │  1. POST slug:storage/files            (texte → fichier .md)
                   │  2. POST …/knowledge_bases/{id}/documents (fichier → document de la base)
                   ▼  répond tout de suite « indexation lancée »
                 Storage, en tâche de fond : lecture → découpage → embeddings → index   (~10 s)
                   ▼
                 base M15_rag_redaction_code  ◄── outil base_equipe (file_search) du même agent
                                              ◄── agent « M15_Consultation base équipe_code » (lecture seule)
```

## Deux agents sur la même base

| Agent | Outils | Pour qui |
|---|---|---|
| `M15_Rédacteur de documents_code` | `integrer_document` (écriture, accord demandé) + `base_equipe` (lecture) | les rédacteurs |
| `M15_Consultation base équipe_code` | `base_equipe` (lecture) **seulement** | tous les autres |

La lecture seule vient des **outils**, pas du prompt : sans outil d'écriture, l'agent ne peut rien verser, même
si on le lui demande. Il répond alors qu'il est en lecture seule et renvoie vers le rédacteur. Pour réserver le
rédacteur à quelques personnes, on règle ses droits d'accès (voir M7).

## Pourquoi un outil, et pas « juste » le chat

- Un texte **collé** dans le chat n'est pas embeddé : le modèle le lit, c'est tout.
- Un fichier **joint** est embeddé, mais dans un index propre à la conversation, qui expire
  (`scope: conversation`). Il n'entre pas dans la base.
- L'outil `file_search` **lit** la base, il ne peut pas y écrire.

Pour écrire dans la base, l'agent a donc besoin d'un outil d'écriture. Ici, c'est un outil `function`
branché sur un webhook.

## Code

| Fichier | Rôle |
|---|---|
| `creer_base.py` | crée la base `M15_rag_redaction_code` (vide, preset « Qualité ») |
| `automatisation/integrer.yml` | le webhook : contrôle des arguments → fichier Storage → document de la base |
| `creer_webhook.py` | pousse le webhook dans le workspace (remplace `SLUG`, `NOM`, `BASE_ID`) |
| `instructions.md` | le rôle de l'agent : rédiger, ne rien inventer, verser seulement sur demande |
| `creer_agent.py` | l'agent rédacteur, ses 2 outils, la politique `always_ask`, les suggestions, le thème |
| `lecture.md` | le rôle de l'agent en lecture seule : répondre depuis la base, citer la source, ne rien ajouter |
| `creer_agent_lecture.py` | l'agent en lecture seule (un seul outil : `file_search` sur la base) |
| `tester.py` | le scénario complet, sans intervention : les accords sont donnés par le script |

```bash
python M15/creer_base.py
python M15/creer_webhook.py
python M15/creer_agent.py
python M15/creer_agent_lecture.py
python M15/tester.py        # Bilan : 11 / 11 vérifications OK (testé le 2026-12-16)
```

`tester.py` **vide la base** au départ : c'est une base d'exercice.

## Variante tech2 : le module décrit dans des fichiers

| Fichier | Rôle |
|---|---|
| `tech2/base.yml` | la base `M15_rag_redaction_yml` (vide) |
| `tech2/webhook.yml` | le webhook `M15_integrer_document_yml` : quelle base, quel DSUL (celui de `automatisation/`, commun) |
| `tech2/agents/redacteur/agent.yml` + `AGENT.md` | l'agent `M15_Rédacteur de documents_yml` : `tool_permissions`, `starters`, outil `function` désigné par `webhook:` (slug), outil `file_search` désigné par `base:` (nom) |
| `tech2/agents/lecture/agent.yml` + `AGENT.md` | l'agent `M15_Consultation base équipe_yml` : un seul outil, `file_search` |
| `tech2/deployer.py` | déploie base → webhook → agents ; relançable, ne crée rien en double |

```bash
python M15/tech2/deployer.py
python M15/tester.py --yml  # Bilan : 11 / 11 vérifications OK (testé le 2026-12-16)
```

Dans `agent.yml`, les outils désignent la base et le webhook **par leur nom**, jamais par un id ou une URL :
`deployer.py` remplace `base:` par `vector_store_id` et `webhook:` par l'`url` complète du webhook.

## Ce que vérifie le test

| Étape | Attendu | Mesuré |
|---|---|---|
| rédiger une fiche courte | brouillon affiché, rien de versé | ~4 s |
| « verse-le dans la base » | tâche suspendue (`input-required`), outil `integrer_document` | ~4 s |
| l'utilisateur refuse | rien n'est versé, l'agent le dit | |
| « finalement oui », l'utilisateur accepte | le webhook répond `indexation lancée` | ~1,5 s |
| indexation | document `completed` | ~10 s |
| recherche dans la base | le chunk est retrouvé | score ~0,80 |
| nouvelle conversation : « quel est le code wifi ? » | l'agent répond depuis la base et cite le document | ~2 s |
| document long (README de M14, 1 100 mots) | l'agent réécrit les 1 100 mots dans l'appel d'outil | **~12-14 s** |
| agent en lecture seule : ses outils | `base_equipe` seulement | |
| lecture seule : « combien de places ? » | « 12 », avec la source | ~2 s |
| lecture seule : « ajoute ce document » | il refuse, renvoie vers le rédacteur, la base est inchangée | ~2 s |

## Formats (vérifiés sur l'instance Alten, 2026-12-16)

- **Outil `function`** : `tools.create(agent, name, type="function", description, url, parameters, headers)`.
  `parameters` est un schéma JSON. Le modèle remplit les arguments, et la plateforme les envoie **tels quels**
  comme corps du POST (`body.titre`, `body.contenu`…).
- **L'appel arrive au nom de l'utilisateur du chat** : `user.id` est rempli dans le webhook, et
  `forwardWorkspaceAuth: true` retransmet son jeton à Storage. On n'a besoin ni de clé API ni de secret, et
  l'utilisateur ne peut écrire que dans une base où il a le droit d'écrire. En-têtes reçus :
  seulement `content-type`.
- **Créer un fichier depuis une automatisation** : `fetch` en `multipart` vers
  `{{global.apiUrl}}/workspaces/slug:storage/files` (champs `file` + `public: 'false'`). C'est le même appel que
  `client.files.upload` du SDK. La réponse est une **liste** : l'id est dans `body[0].id`.
- **Ajouter le fichier à la base** : `POST …/slug:storage/webhooks/v1/knowledge_bases/{id}/documents` avec
  `{native_file_id, tags}`, comme `client.knowledge_bases.documents.add`.
- **Accord humain** : la tâche passe en `input-required` avec `pendingApproval.arguments`, une **chaîne JSON**
  (`json.loads`). La réponse se fait comme en M5 : `taskId` + `contextId` + `{approved, toolCallId}`.

## Pièges

- **Le texte versé n'est pas le brouillon mot pour mot.** Le brouillon est souvent rangé dans un artefact
  (`<pr-artifact …/>`), et le modèle **réécrit** le document au moment de l'appel. Mesuré : même contenu,
  mais un titre retouché et le gras supprimé. C'est une raison de plus pour l'accord humain : l'utilisateur
  approuve le texte qui part réellement, pas celui qu'il a lu plus haut.
- **Limite des 30 s** : le modèle écrit tout le document dans l'appel d'outil. Avec Haiku, 1 100 mots
  prennent ~12-14 s. Au-delà de ~2 500 mots, ou avec un modèle plus lent (Sonnet), on risque le 504.
  Le webhook, lui, répond en ~1,5 s, car il n'attend pas l'indexation.
- **Accents dans le nom de fichier** : Storage les abîme (`réunion` → `rA_union`), et remplace les espaces par
  `_`. Le modèle fournit donc un argument `fichier` en ASCII (`pattern: ^[a-z0-9-]+$`). Le titre avec accents
  reste dans le contenu.
- **Pas de `tools.update`** : pour changer `parameters` ou `url`, il faut supprimer l'outil
  (`client.tools.delete`) puis relancer `creer_agent.py`.
- **« N'invente aucun fait »** : si on demande un document à inventer, l'agent pose des `[À COMPLÉTER]` et
  refuse ensuite de le verser. C'est le comportement voulu, et c'est pourquoi le test long part d'un vrai texte.
- L'agent cherche d'abord dans la base : il signale tout seul une fiche déjà présente sur le même sujet.
