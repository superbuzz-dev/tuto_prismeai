# M2 — Agent simple : support Prisme.ai (1,5 h)

Un premier agent : « Support Prisme.ai » (persona *Expert Prisme.ai*), profil simple (type « Répondeur »),
dans le workspace de M1. **Pas de base de connaissances** : seulement des instructions (`instructions.md`),
qui fixent la mission, la forme des réponses, les limites et la liste des pages de docs.prisme.ai
autorisées en « Pour aller plus loin ». Le RAG arrive en M3. Seul module dont le sujet n'est pas la Ville de Marseille.

- **A / Console** : créer l'agent dans Agent Creator, coller les instructions de `instructions.md`,
  le tester sur 5 questions, le publier.
- **B / Code IDE** : envoyer un message à l'agent publié depuis Python, lire la réponse ; enchaîner
  2 questions dans une conversation.

Livrable : un agent publié qui répond depuis la console et depuis le script.

## Code

| Fichier | Appels du SDK |
|---|---|
| `instructions.md` | le prompt de l'agent (à coller dans la console en partie A) |
| `creer_agent.py` | `agents.create` (ou `agents.update` s'il existe), `agents.publish` ; écrit `AGENT_ID` dans `.env` |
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
| `tech2/agent.yml` | réglages de « M2_Support Prisme.ai_yml » (aucun outil) |
| `tech2/AGENT.md` | le prompt |
| `tech2/deployer.py` | crée l'agent ou le **met à jour**, le publie, lui pose une question |

## La température

`temperature` règle la part de hasard dans la réponse du modèle. Le modèle écrit sa réponse mot après mot
(token après token) : à chaque pas, il attribue une probabilité à chaque suite possible, puis en tire une.

- **0** : il prend presque toujours la suite la plus probable. La même question donne des réponses très
  proches d'une fois sur l'autre, sans être garanties identiques mot pour mot.
- **Valeur plus haute (0,7 à 1)** : les suites moins probables ont plus de chances d'être tirées. Les réponses
  varient davantage et sont plus créatives, mais aussi moins prévisibles, avec plus de risque d'inventer.

| Usage | Température conseillée |
|---|---|
| Support, FAQ, réponses sur documents (M2, M3) | 0 à 0,2 |
| Rédaction, reformulation | 0,3 à 0,7 |
| Idées, brainstorming | 0,7 à 1 |

L'agent de M2 est un agent de support : on veut des réponses stables, fidèles aux instructions et faciles à
tester. D'où `temperature=0` dans `creer_agent.py` et `tech2/agent.yml`.

À essayer : poser 3 fois la même question avec `temperature=0`, puis avec `temperature=1`, et comparer.
La température ne remplace pas de bonnes instructions : un agent à 0 peut se tromper, mais il se trompera
de façon plus constante, donc plus facile à corriger.

## Pièges (constatés sur l'instance Alten, 2026-11-25)

1. La réponse n'a pas de clé `output` : le texte est dans
   `reponse["task"]["output"]["messages"][-1]["parts"][0]["text"]`.
2. Sans `contextId`, la 2e question (« Et comment **la** brancher… ») n'a pas de sens pour l'agent.
3. L'agent doit être publié pour recevoir des messages par l'API.
4. `${date}` dans les instructions : variable remplacée par la plateforme à chaque conversation.
5. Un agent créé par une version antérieure du script garde son outil `knowledge_base` : les scripts le retirent.
