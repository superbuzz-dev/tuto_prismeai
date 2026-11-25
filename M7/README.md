# M7 — Gestion des droits (ACL) (1,5 h)

Qui peut utiliser, qui peut gérer chaque agent. 2 rôles sur un agent : **admin** (gérer l'agent) et
**user** (utiliser l'agent). Scénario : le groupe `frais-admin` gère tous les agents ; le groupe
`frais-utilisateurs` n'utilise que l'orchestrateur, les sous-agents travaillent en coulisses.

- **A / Console** : dans Govern, vérifier les deux groupes et leurs membres ; sur l'orchestrateur,
  frais-admin → admin, frais-utilisateurs → user ; sur les 3 sous-agents, frais-admin → admin seulement ;
  tester avec un compte frais-utilisateurs.
- **B / Code IDE** : les droits par le SDK (`client.access.grant`, `client.access.list`) ; variante
  `tech2/` : section `access:` dans chaque `agent.yml`.

Livrable : la liste des droits affichée pour les 4 agents, et l'accès direct aux sous-agents refusé pour
un compte frais-utilisateurs.

Le module est indépendant : ses 4 agents `M7_Frais - Extracteur|Contrôleur|Rédacteur|Orchestrateur_code`
sont une copie de la chaîne de M6 (seul l'orchestrateur est publié).

## Code

| Fichier | Rôle |
|---|---|
| `creer_agents.py` | les 3 sous-agents puis l'orchestrateur (même chaîne qu'en M6) |
| `droits.py` | `access.grant(agent_id, principal_type="group", principal_id="alten-dev:frais-…", role_slug=…)` pour chaque agent, puis `access.list` |

```bash
python M7/creer_agents.py
python M7/droits.py
```

Attendu (`access.list`) : sur chaque agent, `frais-admin admin` et le créateur `owner` ; sur l'orchestrateur
seul, en plus, `frais-utilisateurs user`.

## Variante tech2 : les droits écrits dans agent.yml

| Fichier | Rôle |
|---|---|
| `tech2/agents/frais-*/agent.yml` + `AGENT.md` | réglages et prompt de chaque agent ; section `access:` (type, id, role) |
| `tech2/deployer.py` | crée ou met à jour les 4 agents ; **ignore** `access:` |
| `tech2/droits.py` | applique la section `access:` (tous les agents, ou ceux passés en argument) |

```bash
python M7/tech2/deployer.py
python M7/tech2/droits.py                         # ou : python M7/tech2/droits.py frais-orchestrateur
```

## Pièges

1. L'agent doit déjà exister : les droits se posent après sa création (`deployer.py` ignore `access:`).
2. `owner` est réservé au créateur : il ne s'accorde pas.
3. Un groupe se désigne par `<org>:<groupe>` (`alten-dev:frais-admin`), pas par son seul nom.
4. `grant` relancé sur un droit déjà posé lève `ConflictError` (409 « This binding already exists ») : les scripts
   l'ignorent, ils sont donc relançables. Changer le rôle d'un groupe : `revoke` puis `grant`.
5. Retirer un droit : `client.access.revoke(agent_id, principal_type, principal_id)`.
