# M9 — Supervision et monitoring (1,5 h)

Activité (Builder), Insights, API events, sur les agents et l'automatisation (webhook) de M2 → M8 (page web comprise).

- **A / Console** : retrouver les exécutions, suivre un correlationId, diagnostiquer 2 pannes (agent dépublié, clé MCP révoquée).
- **B / Code IDE** : `sante.py` : events des dernières 24 h, appels / erreurs / taux / durée, code retour non nul au-delà de 5 %.

Livrable : les 2 pannes diagnostiquées et le rapport de santé.

## Code

```bash
python M9/sante.py                       # 24 h, code retour 1 si taux d'erreur > 5 %
python M9/sante.py --heures 2 --seuil 10
```
