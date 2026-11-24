# M3 — Agent simple + RAG Ville de Marseille (2,5 h)

1 base de connaissances avec les 8 documents de `documents/` (6 pages marseille.fr + 2 PDF), preset **Qualité** :
« M3_rag_vdm » (console) et « M3_rag_vdm_code » (script) ; 1 agent simple « M3_Démarches usagers » (console) et « M3_Démarches usagers_code » (script) relié à la base.
RAG construit uniquement avec les fonctions Prisme.ai : pas de découpage ni d'embedding maison.

| Preset console | Ce qu'il règle (relu sur M3_rag_vdm) |
|---|---|
| Qualité | analyse des fichiers `unstructured`, découpage sémantique de 500 à 2000 tokens, embedding `text-embedding-3-large` |

- **A / Console** : créer la base (preset Qualité), importer les 8 documents, relier la base à l'agent, 10 questions.
- **B / Code IDE** : même base et même agent par le SDK ; comparer la recherche seule et la réponse de l'agent.

Livrable : une base indexée et un agent qui répond avec sources.

## Code

Uniquement les appels du SDK, sans bibliothèque maison :

| Fichier | Appels du SDK |
|---|---|
| `creer_base.py` | `knowledge_bases.create` (réglages Qualité), `files.upload`, `knowledge_bases.documents.add`, `knowledge_bases.get` (attente de l'indexation) |
| `agent_rag.py` | `agents.create`, `tools.create` (outil `file_search` sur la base), `agents.publish`, `agents.messages.send` |
| `comparer.py` | `knowledge_bases.search` (3 passages et leur score), puis `agents.messages.send`, sur 3 questions |

| Système | Commandes |
|---|---|
| Linux / macOS | `python M3/creer_base.py`, puis `python M3/agent_rag.py`, puis `python M3/comparer.py` |
| Windows | `python M3\creer_base.py`, puis `python M3\agent_rag.py`, puis `python M3\comparer.py` |

### Variante `tech2/` : tout le module décrit dans des fichiers

| Fichier | Rôle |
|---|---|
| `tech2/rag.yml` | la base « M3_rag_vdm_yml » : analyse, découpage, dossier des documents |
| `tech2/agent.yml` | l'agent « M3_Démarches usagers_yml » (profil, modèle) et son outil `file_search`, qui désigne la base **par son nom** |
| `tech2/AGENT.md` | le prompt |
| `tech2/deployer.py` | déploie dans l'ordre : la base (créée, documents manquants ajoutés, attente de l'indexation), puis l'agent (créé ou **mis à jour**, outil recréé), le publie et lui pose une question |

Pour changer le module : modifier un des fichiers, puis relancer
`python M3/tech2/deployer.py` (Windows : `python M3\tech2\deployer.py`).
Si `parser` ou `chunking_strategy` change dans `rag.yml`, le script prévient sans modifier la base :
il faut tout réindexer (supprimer la base, relancer).
