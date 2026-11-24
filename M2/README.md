# M2 — Agent simple (1,5 h)

1 agent « Assistant simple » (console) et sa version « Assistant simple_code » (script) :
profil simple, modèle Haiku, quelques lignes d'instructions. Aucun outil, aucun document : le RAG arrive en M3.

- **A / Console** : créer l'agent dans Agent Creator, le tester sur 5 questions, changer une consigne
  et voir l'effet, le publier.
- **B / Code IDE** : créer le même agent par le SDK, le publier, lui envoyer un message,
  enchaîner 2 questions avec le `contextId`.

Livrable : un agent publié qui répond depuis la console et depuis le script.

## Code

Uniquement les appels du SDK, sans bibliothèque maison :

| Fichier | Appels du SDK |
|---|---|
| `agent_base.py` | `client.agents.create`, `client.agents.publish`, `client.agents.messages.send` |
| `discuter.py` | `client.agents.messages.send` deux fois, la 2e avec le `contextId` de la 1re |

| Système | Commandes |
|---|---|
| Linux / macOS | `python M2/agent_base.py` puis `python M2/discuter.py` |
| Windows | `python M2\agent_base.py` puis `python M2\discuter.py` |
