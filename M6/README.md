# M6 — Orchestrateur multi-agents (3 h)

Chaîne de traitement des frais (ticket de resto) : orchestrateur « Frais - Orchestrateur » (Sonnet)
et 3 sous-agents simples (Haiku) : Extracteur, Contrôleur, Rédacteur.
Matière première : `/mnt/data/workspace/prismeai/tuto/` (atelier 3 de `tutoriel.md`).

- **A / Console** : créer les 3 sous-agents puis l'orchestrateur, tester 3 tickets, publier l'orchestrateur seul.
- **B / Code IDE** : `agents/frais-*/agent.yml` + `AGENT.md`, `create_agent.py`, `apply_acl.py`
  (frais-admin = tous les agents, frais-utilisateurs = l'orchestrateur seul).

Livrable : les 3 tickets traités, la trace des délégations, l'accès direct aux sous-agents refusé.

## Code

```bash
python M6/create_agent.py frais-extracteur
python M6/create_agent.py frais-controleur
python M6/create_agent.py frais-redacteur
python M6/create_agent.py frais-orchestrateur   # en dernier : échoue si un sous-agent manque
python M6/apply_acl.py frais-*                  # depuis le dossier M6/agents, ou « frais-* » tel quel
python M6/tester.py                             # les 3 tickets de tickets/
```
