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
| [M14](M14/) | Aide au novice dans un agent : description, suggestions, fiche d'aide, skill, guide (base + page), exemples, sous-agent support, badges d'origine, hors plan |
| [M15](M15/) | Agent rédacteur qui verse ses documents dans la base de connaissances (outil function → webhook → Storage), après accord de l'utilisateur, hors plan |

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

## Thèmes : retrouver les agents dans l'Explorer de Secure Chat

Avec des dizaines d'agents, l'Explorer de Secure Chat (« Espace Agents », `/apps/secure-chat/explore`)
devient vite une longue grille. Chaque agent de la formation porte donc le **thème de son module**, dans
deux champs de l'agent :

- `tags` : chaque tag devient un **bouton de filtre** au-dessus de la grille (« Tous », puis un bouton par
  tag avec le nombre d'agents) ; c'est le champ qui sert à s'y retrouver ;
- `category` : une **étiquette** sur la carte de l'agent, sans filtre.

| Module | Thème |
|---|---|
| M2 | Support Prisme.ai |
| M3 | Démarches |
| M4 | Sécurité |
| M5 | Équipements |
| M6 | Notes de frais |
| M7 | Droits d'accès |
| M8 | Automatisation |
| M10 | Rédaction |
| M11 | Finance |
| M13 | Prompts |
| M14 | Aide |
| M15 | Base de connaissances |
| bonus | App web |

M0, M1, M9 et M12 ne créent pas d'agent (M12 réutilise celui de M11).

Où c'est écrit :

- variante `tech2/` : deux lignes dans le `agent.yml`, passées telles quelles à l'API comme les autres clés :
  ```yaml
  category: "Démarches"
  tags: ["Démarches"]
  ```
- script `MX_…_code` : une variable `theme` en tête du script, puis
  `client.agents.update(agent["id"], category=theme, tags=[theme])` juste avant la publication
  (un agent déjà créé reçoit donc aussi son thème quand on relance le script).

À savoir :

- un changement de `tags` ou `category` reste en **brouillon** : l'Explorer ne le montre qu'après
  `client.agents.publish(...)` (les scripts et les `deployer.py` publient déjà) ;
- les sous-agents de M6 et M7 portent aussi le thème, mais ne sont pas publiés : seul l'orchestrateur
  apparaît dans l'Explorer ;
- un seul tag par agent, pris dans le tableau ci-dessus : chaque nouveau tag ajoute un bouton dans
  l'Explorer, pour tous les utilisateurs de l'organisation ; pas de tag de test ;
- l'Explorer charge les agents par lots de 50 (« Voir plus ») ; le filtre semble ne porter que sur les
  agents déjà chargés.

L'ancienne version (plan v2, UC0 → UC3) est conservée dans git : tag `v2-final`.
