# UC2 — Où ranger les signalements : variante A ou B ?

Même jeu de 2 000 signalements historiques (`ucs/uc2-signalement/donnees/generer_csv.py`), mêmes
questions, mêmes chiffres (vérifié par `tests/e2e/test_uc2_donnees.py`).

| | **A — app Collection du workspace** | **B — produit Collections** |
|---|---|---|
| Où vit le schéma | `workspace/imports/Signalements.yml`, **versionné dans git** avec le workspace | créé par API (`variante_b/importer.py`) à partir de `donnees/schema.yml` |
| Identifiant | le nom de l'instance (`Signalements`) | `collection_id`, enregistré dans `config.value.collections.signalements` |
| Accès depuis une automation | direct : `Signalements.insert / find / updateOne / aggregate` | par `fetch` sur l'API REST |
| Accès depuis Python | via des webhooks qu'on écrit (`uc2a-signalements-importer`, `-stats`) | API REST prête (`/v1/collections/:id/data`, `/aggregate`) |
| Accès depuis un agent | outil `function` vers un webhook qu'on écrit | **serveur MCP prêt** : `data_count`, `data_aggregate`, `data_query`… |
| Contrôle d'accès | celui du workspace + la clé des webhooks ; on choisit exactement ce qui est exposé | celui de l'organisation : le MCP global voit **toutes** les collections de son propriétaire ; l'URL `…/v1/collections/<id>/mcp` le **limite à une collection** (agent UC3) — mais tous ses outils, écriture comprise, restent visibles |
| Contraintes (unicité, index) | `uniques`, `indexes` dans l'import | non exposées par l'API de création |
| Import de 2 000 lignes | 5 s (insertions en boucle : pas d'`insertMany` dans l'app sur Alten) | 4 s (lots de 100) |
| Mise en œuvre | plus de code (webhooks, liste blanche des champs, clé) | quasi nulle |

## Ce qu'on retient pour la solution

- **Les signalements « vivants » (UC2) restent en variante A.** L'agent grand public ne passe que
  par deux webhooks qui valident tout (Custom Code), n'exposent ni adresse ni description au suivi,
  et sont protégés par clé. Le schéma, l'unicité du numéro et les index sont versionnés.
- **La variante B sert l'analyse interne (UC3).** Le MCP de Collections donne à un agent des requêtes
  et agrégations libres (« combien de signalements voirie ouverts dans le 6e ? ») sans écrire de code :
  c'est puissant, donc réservé à un agent interne, jamais à l'agent public.

## Pièges rencontrés (instance Alten, 2026-11)

- `{{secret.x}}` n'est **pas** résolu dans `set`, `conditions` ni dans les paramètres Custom Code :
  passer par la config (`webhookApiKey: '{{secret.webhookApiKey}}'` dans `index.yml`, lue `{{config.webhookApiKey}}`).
  Sans ce détour, le contrôle de clé comparait à une chaîne vide (webhook ouvert à tous).
- `on:` d'un `repeat` est lu `true:` par YAML 1.1 : la boucle ne s'exécute pas, sans erreur. Écrire `'on':`.
- Pas de littéral `[…]` ni `{…}` dans une expression : liste blanche avec `matches regex("^(a|b)$")`.
- `GET …/data` du produit Collections renvoie le nombre de la **page**, pas le total : compter par agrégation.
- Pas de filtre d'outils sur un serveur MCP d'agent (`tool_filter` ignoré) : les outils d'écriture du MCP
  Collections (`<nom>__data_delete`…) sont mis en approbation `always_ask` (UC3).
