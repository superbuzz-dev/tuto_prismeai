# M3 — Agent simple + RAG Ville de Marseille (2,5 h)

1 base de connaissances avec les 8 documents de `documents/` (6 pages marseille.fr + 2 PDF), preset **Qualité** :
« rag_vdm_console » (console) et « rag_vdm_code » (script) ; 1 agent simple « Démarches usagers_code » relié à la base.
RAG construit uniquement avec les fonctions Prisme.ai : pas de découpage ni d'embedding maison.

| Preset console | Ce qu'il règle (relu sur rag_vdm_console) |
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
