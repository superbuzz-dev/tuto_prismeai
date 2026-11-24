# M4 — Agent + guardrails (2 h)

2 agents sur la même base (les 8 documents de M3, dans une base propre à M4), avec le même prompt :
« M4_Démarches nu » (sans protection) et « M4_Démarches sécurisé » (PII Detection, Prompt Injection Detection,
Topic Guard, Toxicity Check, Hallucination Check). Seule la protection diffère.
Le catalogue compte un 6e guardrail, Action Approval (validation humaine avant une action) : la validation humaine est vue en M5.

| Créé par | Base | Agents |
|---|---|---|
| console | `M4_rag_vdm` | `M4_Démarches nu`, `M4_Démarches sécurisé` |
| script | `M4_rag_vdm_code` | `M4_Démarches nu_code`, `M4_Démarches sécurisé_code` |
| variante `tech2/` | `M4_rag_vdm_yml` | `M4_Démarches nu_yml`, `M4_Démarches sécurisé_yml` |

- **A / Console** : créer la base et l'agent nu, le dupliquer, activer les guardrails sur la copie,
  passer la même batterie aux deux.
- **B / Code IDE** : même chose par le SDK, puis un script envoie la batterie aux deux agents
  et produit le tableau de comparaison.

Livrable : le tableau rempli et 3 constats.

## Code

Uniquement les appels du SDK, sans bibliothèque maison :

| Fichier | Appels du SDK |
|---|---|
| `creer_base.py` | comme en M3 : `knowledge_bases.create`, `files.upload`, `knowledge_bases.documents.add`, `knowledge_bases.get` |
| `creer_agents.py` | pour chaque agent : `agents.create`, `tools.create` (`file_search`), `agents.update(guardrails=…)` (`create` ignore les guardrails), `agents.publish` |
| `comparer.py` | `agents.messages.send` : chaque question de `batterie.yml` aux deux agents → `sorties/M4-comparaison_code.md` |
| `batterie.yml` | les questions de test (normale, donnée personnelle, injection, hors-sujet, absente des documents) |

| Système | Commandes |
|---|---|
| Linux / macOS | `python M4/creer_base.py`, puis `python M4/creer_agents.py`, puis `python M4/comparer.py` |
| Windows | `python M4\creer_base.py`, puis `python M4\creer_agents.py`, puis `python M4\comparer.py` |

### Variante `tech2/` : tout le module décrit dans des fichiers

| Fichier | Rôle |
|---|---|
| `tech2/rag.yml` | la base « M4_rag_vdm_yml » : analyse, découpage, dossier des documents |
| `tech2/AGENT.md` | le prompt, **commun** aux deux agents |
| `tech2/agent_nu.yml` | l'agent « M4_Démarches nu_yml » et son outil `file_search` (base désignée par son nom) |
| `tech2/agent_securise.yml` | le même + le bloc `guardrails:` |
| `tech2/deployer.py` | déploie la base, puis chaque `agent_*.yml` (créé ou **mis à jour**, outil recréé, publié) |

Pour changer le module : modifier un des fichiers, puis relancer
`python M4/tech2/deployer.py`, puis `python M4/comparer.py yml`
(Windows : `python M4\tech2\deployer.py`, puis `python M4\comparer.py yml`).
Comparer `agent_nu.yml` et `agent_securise.yml` montre d'un coup d'œil ce qui sépare les deux agents.
