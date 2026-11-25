# M9 — Supervision et monitoring (1,5 h)

Savoir où regarder quand ça ne marche pas, sur les agents et l'automatisation (webhook) de M2 → M8.

| Outil | Ce qu'on y voit | Quand l'ouvrir |
|---|---|---|
| Activité (Builder) | exécutions des automatisations, events émis, erreurs | une automatisation (webhook) répond mal |
| Insights | usage, conversations et coûts des agents | un agent répond mal ou coûte trop |
| API events | les mêmes events, filtrables par script | surveillance automatique |

- **A / Console** : retrouver l'exécution de la question curl de M8 dans l'Activité ; suivre un correlationId
  de l'orchestrateur M6 jusqu'aux 3 sous-agents ; lire les conversations de l'agent support (M2) dans Insights ;
  diagnostiquer 2 pannes, puis tout remettre en état.
- **B / Code IDE** : `sante.py`, le rapport de santé des dernières 24 h.

Livrable : les 2 pannes diagnostiquées et le rapport de santé généré par script.

## Code

```bash
python M9/sante.py                 # code retour 1 si le taux d'erreur dépasse 5 %
python M9/sante.py --seuil 10
```

| Source | Appel | Ce qu'on en tire |
|---|---|---|
| automatisations | `GET /workspaces/{id}/events?afterDate=…&limit=100&page=0` (REST) | events `runtime.automations.executed` : appels, durée (`aggPayload.duration`), erreur si l'output porte une clé `erreur` |
| agents `MX_…` | `client.analytics.get(agent_id, period="1d")` (SDK) | `llm_calls`, `performance.error_count`, `performance.p50_ms` |

Sortie : une ligne par automatisation et par agent (appels / erreurs / taux / durée), un total, et le code
retour (0 ou 1) pour un cron ou une CI.

## Les 2 pannes

| Panne | Provoquer | Constater | Réparer |
|---|---|---|---|
| 1. agent dépublié | console : dépublier `M8_Démarches_code` (code : `POST …/agent-factory/webhooks/v1/agents/{id}/unpublish`, absent du SDK) | `python M8/appeler.py "…"` → 502, output `403 AGENT_NOT_PUBLISHED` ; `sante.py` : `M8_demander_code` en erreur | republier (`client.agents.publish`) |
| 2. clé MCP révoquée | console Collections › Partage : révoquer la clé de `M5_Équipements municipaux_yml` | dans la conversation de l'agent `M5_Équipements_yml` : erreur d'outil | `python M5/tech2/deployer.py` (recrée la clé et l'outil MCP ; `M5/creer_agent.py`, lui, ne touche pas à un agent existant) |

## Pièges (constatés sur l'instance Alten, 2026-11-25)

1. « Valide » dans l'Activité veut dire que l'automatisation s'est exécutée, pas que l'agent a répondu :
   toujours lire l'output (panne 1 : exécution « valide », output en erreur 403).
2. **API events : la 1re page est `page=0`.** Avec `page=1`, on saute la 1re page sans erreur.
3. `period` de `analytics.get` : `1d` (24 h, par heure), `7d`, `30d` ; une valeur inconnue (`24h`, `day`…)
   est acceptée et vaut 30 jours, sans erreur.
4. `client.activity.list()` du SDK est inutilisable : l'API exige un `agent_id` que la méthode ne transmet pas.
5. Pour les gros events, l'output est parfois rendu en texte (`"{'erreur': …}"`) au lieu d'un objet.
6. L'analytics d'un agent ne compte pas comme erreur un échec d'outil : l'agent console « Support Prisme.ai »
   qui renvoie `Bad replace() arguments` affiche `error_count: 0`.
