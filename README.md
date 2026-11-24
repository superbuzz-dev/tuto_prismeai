# Formation Prisme.ai pour développeurs — partie code

Code IDE de la formation (plan v3, 20 h, M0 → M10), fil rouge Ville de Marseille.
Un dossier par module ; chaque module se fait d'abord dans la console (A), puis en code (B).

| Module | Sujet |
|---|---|
| [M0](M0/) | Configurer son poste |
| [M1](M1/) | Créer un workspace |
| [M2](M2/) | Agent simple : support Prisme.ai |
| [M3](M3/) | Agent simple + RAG Ville de Marseille |
| [M4](M4/) | Agent + guardrails + sécurité |
| [M5](M5/) | Agent simple + Collection (serveur MCP) |
| [M6](M6/) | Orchestrateur multi-agents |
| [M7](M7/) | Automatisation (webhook) |
| [M8](M8/) | App web : page Builder |
| [M9](M9/) | Supervision et monitoring |
| [M10](M10/) | FinOps et quiz final |

## Démarrage

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env      # URL de l'API, jeton, WORKSPACE_ID (M1)
```

`commun.py` regroupe les quelques fonctions partagées à partir de M2 (client SDK, agent retrouvé par son nom,
déploiement d'un dossier `agent/`, envoi d'un message). M0 et M1 utilisent le SDK sans intermédiaire.

Ménage de la plateforme (anciens agents, bases, collections, workspaces) : `python menage.py` (inventaire),
puis `python menage.py --supprimer` (confirmation demandée).

L'ancienne version (plan v2, UC0 → UC3) est conservée dans git : tag `v2-final`.
