# M2 — Agent simple : support Prisme.ai (1,5 h)

Un premier agent nourri par la doc et la FAQ : « Support Prisme.ai », profil simple (type « Répondeur »),
dans le workspace de M1 ; ressource = la base Knowledges `prisme-docs` (docs.prisme.ai + FAQ, 37 documents),
qui existe déjà sur l'instance Alten. Seul module dont le sujet n'est pas la Ville de Marseille.

- **A / Console** : créer l'agent dans Agent Creator (instructions courtes, « je ne sais pas » si hors doc),
  brancher la base, le tester sur 5 questions, le publier.
- **B / Code IDE** : envoyer un message à l'agent publié depuis Python, lire la réponse ; enchaîner
  2 questions dans une conversation.

Livrable : un agent publié qui répond depuis la console et depuis le script.

## Code

| Fichier | Appels du SDK |
|---|---|
| `creer_agent.py` | `agents.create`, `tools.create` (file_search sur `prisme-docs`), `agents.publish` ; écrit `AGENT_ID` dans `.env` |
| `question_agent.py` | `agents.messages.send` ; `conversations.create` puis 2 questions avec le même `contextId` |

```bash
python M2/creer_agent.py        # l'agent « M2_Support Prisme.ai_code » ; ou AGENT_ID copié depuis la console
python M2/question_agent.py
```

`AGENT_ID` : écrit par `creer_agent.py`, ou copié depuis l'URL de l'agent console (`…/agent-factory/agent_…`)
pour interroger l'agent de la partie A.

### Variante `tech2/` : l'agent décrit dans des fichiers

| Fichier | Rôle |
|---|---|
| `tech2/agent.yml` | réglages de « M2_Support Prisme.ai_yml » et son outil (`base: prisme-docs`, retrouvée par son nom) |
| `tech2/AGENT.md` | le prompt |
| `tech2/creer_agent.py` | crée l'agent ou le **met à jour**, (re)crée l'outil, le publie, lui pose une question |

## Pièges (constatés sur l'instance Alten, 2026-11-25)

1. La réponse n'a pas de clé `output` : le texte est dans
   `reponse["task"]["output"]["messages"][-1]["parts"][0]["text"]`.
2. Sans `contextId`, la 2e question (« Et comment **la** brancher… ») n'a pas de sens pour l'agent.
3. L'agent doit être publié pour recevoir des messages par l'API.
