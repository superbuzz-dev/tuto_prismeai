# M6 — Orchestrateur multi-agents (3 h)

Chaîne de traitement des frais (ticket de resto) : un orchestrateur (profil `orchestrator`, Sonnet)
et 3 sous-agents simples (Haiku) : Extracteur, Contrôleur, Rédacteur.
Matière première : `/mnt/data/workspace/prismeai/tuto/` (atelier 3 de `tutoriel.md`).

| Créé par | Agents |
|---|---|
| console | `M6_Frais - Extracteur`, `M6_Frais - Contrôleur`, `M6_Frais - Rédacteur`, `M6_Frais - Orchestrateur` |
| script | les mêmes + `_code` |
| variante `tech2/` | les mêmes + `_yml` |

- **A / Console** : créer les 3 sous-agents puis l'orchestrateur, tester 3 tickets, publier l'orchestrateur seul.
- **B / Code IDE** : créer la chaîne par le SDK, poser les droits
  (`frais-admin` = tous les agents, `frais-utilisateurs` = l'orchestrateur seul), passer les 3 tickets.

Livrable : les 3 tickets traités, la trace des délégations, l'accès direct aux sous-agents refusé.

## Code

Uniquement les appels du SDK, sans bibliothèque maison :

| Fichier | Appels du SDK |
|---|---|
| `creer_agents.py` | `agents.create` × 3 (sous-agents), puis `agents.create(profile="orchestrator", sub_agents=[{agent_id, name, description}])`, `agents.publish` (l'orchestrateur seul) |
| `droits.py` | `access.grant` (groupe, rôle), `access.list` |
| `tester.py` | `agents.messages.send` : les 3 tickets de `tickets/` à l'orchestrateur |

Dans `sub_agents`, `name` est le nom d'outil sous lequel l'orchestrateur voit le sous-agent :
c'est ce nom (`frais_extracteur`…) que cite son prompt.

| Système | Commandes |
|---|---|
| Linux / macOS | `python M6/creer_agents.py`, puis `python M6/droits.py`, puis `python M6/tester.py` |
| Windows | `python M6\creer_agents.py`, puis `python M6\droits.py`, puis `python M6\tester.py` |

Attendu : ticket 1 conforme ; 2 non conforme (> 25 € par personne) ; 3 à vérifier (4 couverts, invités non nommés).

### Variante `tech2/` : toute la chaîne décrite dans des fichiers

| Fichier | Rôle |
|---|---|
| `tech2/agents/frais-*/AGENT.md` | le prompt de chaque agent |
| `tech2/agents/frais-*/agent.yml` | réglages (profil, modèle), `publish`, `access` (droits) ; pour l'orchestrateur, `sub_agents` : `{agent: <nom>, outil: <nom d'outil>}` |
| `tech2/deployer.py` | déploie les sous-agents, puis l'orchestrateur (créés ou **mis à jour**), pose les droits, publie l'orchestrateur |

Pour changer la chaîne : modifier un des fichiers, puis relancer
`python M6/tech2/deployer.py`, puis `python M6/tester.py yml`
(Windows : `python M6\tech2\deployer.py`, puis `python M6\tester.py yml`).
