# M2 — Agent simple : support Prisme.ai (1,5 h)

1 agent « Support Prisme.ai », profil simple ; ressources = documentation Prisme.ai + FAQ.

- **A / Console** : créer l'agent, ajouter la doc et la FAQ, tester sur 5 questions, publier.
- **B / Code IDE** : envoyer un message à l'agent publié, garder l'identifiant de conversation pour enchaîner 2 questions.

Livrable : un agent publié qui répond depuis la console et depuis le script.

## Code

| Fichier | Rôle |
|---|---|
| `agent/agent.yml`, `agent/AGENT.md` | définition et prompt de l'agent |
| `creer_base.py` | base Knowledges « support-prisme-ai » : pages de doc et FAQ ajoutées par URL |
| `deployer.py` | crée / met à jour l'agent (retrouvé par son nom), le relie à la base, le publie |
| `discuter.py` | 2 questions enchaînées dans la même conversation (`contextId`) |

```bash
python M2/creer_base.py && python M2/deployer.py && python M2/discuter.py
```
