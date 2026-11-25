# M10 — FinOps et quiz final (1,5 h)

Le plus petit modèle et le plus petit profil qui suffisent : consommation en tokens et coût des agents
M2 → M8, budgets des profils.

| Repère (relevé le 13/11/2026) | Prix entrée / sortie ($ par million de tokens) ou budget | Utilisé en |
|---|---|---|
| claude-haiku-5-5 | 0,10 / 0,50 | sous-agents M6 |
| claude-sonnet-5-5 | 2 / 10 | orchestrateur M6 |
| Profil simple | 50k tokens | M2, M3, M5 |
| Profil orchestrator | 300k tokens, 5 $, profondeur 3 | M6 |

Les 4 règles : le plus petit modèle qui suffit ; le plus petit profil qui suffit ; peu de morceaux retrouvés
par le RAG ; un plafond de budget sur chaque agent.

- **A / Console** : dans Insights, les coûts de la journée par agent et par modèle ; sur les tickets de M6,
  la part de l'orchestrateur (Sonnet) et celle des sous-agents (Haiku) ; abaisser le budget d'un agent de
  test, le relancer, constater l'arrêt.
- **B / Code IDE** : le tableau des coûts par agent ; le Rédacteur des frais passé de Haiku à Sonnet,
  comparer coût et qualité, puis revenir à Haiku.

Livrable : le tableau de coûts par agent, une recommandation de modèle argumentée, le quiz rempli ([quiz.md](quiz.md)).

Le module est indépendant : son agent `M10_Frais - Rédacteur_code` (copie du Rédacteur de M6) ; `couts.py`
lit la consommation de tous les agents `MX_…` sans les modifier.

## Code

| Fichier | Appels |
|---|---|
| `couts.py` | `client.analytics.get(agent_id, period="1d")` par agent : tokens d'entrée et de sortie, coût de la plateforme ; coût recalculé = tokens × prix repères ; total par modèle |
| `redacteur_modeles.py` | crée le Rédacteur (Haiku), envoie les 3 tickets de `cas.yml`, passe en Sonnet (`agents.update(model=…)` + `publish`), renvoie les 3 tickets, remet Haiku ; coût de chaque réponse (`task.usage`) ; textes dans `sorties/M10-redacteur_code.md` |
| `cas.yml` | les 3 tickets de M6, tels que le Rédacteur les reçoit dans la chaîne (dépense + décision du contrôle) |

```bash
python M10/couts.py                  # 24 h ; --periode 7d ou 30d
python M10/redacteur_modeles.py
```

Mesuré le 25/11/2026 sur les 3 tickets : Haiku ≈ 0,0008 $, Sonnet ≈ 0,017 $ (environ 20 fois plus),
pour des messages de qualité comparable : Haiku suffit pour ce rôle.

## Variante tech2 : le modèle écrit dans agent.yml

| Fichier | Rôle |
|---|---|
| `tech2/agent.yml` + `tech2/AGENT.md` | le Rédacteur `M10_Frais - Rédacteur_yml` (réglages + prompt) |
| `tech2/deployer.py` | crée ou met à jour l'agent, le publie |
| `tech2/tester.py` | les 3 tickets : coût de chaque réponse, textes dans `sorties/M10-redacteur_yml_<modèle>.md` |

```bash
python M10/tech2/deployer.py && python M10/tech2/tester.py      # Haiku
# dans tech2/agent.yml : model: claude-sonnet-5-5
python M10/tech2/deployer.py && python M10/tech2/tester.py      # Sonnet, puis comparer les 2 fichiers
# remettre model: claude-haiku-5-5 et relancer deployer.py
```

## Pièges (constatés sur l'instance Alten, 2026-11-25)

1. Changer le modèle sans republier ne change rien : un message part vers la version **publiée**.
2. `task.usage` (une réponse) donne `input_tokens`, `output_tokens`, `cost` et les prix appliqués
   (`carbon.pricing`). Pour un orchestrateur, c'est l'usage vu depuis l'orchestrateur, au prix de son modèle : pour la part de
   chaque sous-agent, lire Insights.
3. Le coût de la plateforme est souvent **plus bas** que tokens × prix : à prompt identique, le 1er envoi coûte
   plus cher et les suivants beaucoup moins, signe probable d'un cache des prompts (non détaillé par l'API).
   Le coût de référence est celui de la plateforme (`cost`).
4. `period` de `analytics.get` : `1d`, `7d`, `30d` seulement ; une autre valeur vaut 30 jours, sans erreur.
