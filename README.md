# Formation Prisme.ai pour développeurs — partie code

Code IDE de la formation (plan v3, 19,5 h, M0 → M10), fil rouge Ville de Marseille.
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
| [M7](M7/) | Gestion des droits (ACL) |
| [M8](M8/) | Automatisation (webhook) |
| [M9](M9/) | Supervision et monitoring |
| [M10](M10/) | FinOps et quiz final |
| [bonus](bonus_app_web/) | App web : page Builder (hors plan) |
| [M11](M11/) | Use case : analyse financière comparative (Streamlit → webhook → agent), hors plan |
| [M12](M12/) | Même use case dans une page Builder (page → automatisation → webhook M11 → agent), hors plan |
| [M13](M13/) | Bibliothèque de prompts : agent « atelier » (intention → prompt) + Prompt Library de la plateforme, hors plan |

## Démarrage

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env      # URL de l'API, jeton, WORKSPACE_ID (M1)
```

Chaque module est indépendant : il crée ses propres agents et bases, nommés `MX_<nom>_code` (script) ou
`MX_<nom>_yml` (variante `tech2/`, le module décrit dans des fichiers). Tous les scripts utilisent le SDK
(et httpx pour ce qu'il ne couvre pas) sans bibliothèque maison.

Ménage de la plateforme (les objets créés par les scripts, `MX_…_code` / `MX_…_yml`) : `python menage.py`
(inventaire), `python menage.py --module M3 --variante yml` (filtres), puis `--supprimer` (confirmation demandée).
Les objets créés dans la console (sans suffixe) ne sont jamais touchés.

L'ancienne version (plan v2, UC0 → UC3) est conservée dans git : tag `v2-final`.
