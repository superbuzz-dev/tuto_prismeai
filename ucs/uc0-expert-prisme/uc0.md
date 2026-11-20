# UC0 — Expert Prisme.ai

Agent de FAQ sur la plateforme Prisme.ai pour les stagiaires (modules M3, refait en code en M11).
Il répond avec ses connaissances et renvoie vers les pages officielles listées dans son prompt.

## Composants

| Brique | UC0 |
|---|---|
| Agent | « Expert Prisme.ai », profil `simple` (le plus léger), modèle `models.defaut`, publié |
| Prompt | `agent/AGENT.md` : périmètre, ton, liste des liens de la documentation officielle |
| Mémoire | section `memoire` de `agent.yml` : mémoire de travail (la conversation) seulement, ni session ni long terme |
| RAG | aucun |
| Outils | aucun |
| Données | aucune |
| Garde-fous | aucun (public formation, pas d'outil, pas de données) |
| Workspace | rien de spécifique dans `workspace/` |

## Fichiers

- `agent/agent.yml` : réglages de l'agent (nom, profil, modèle, publication).
- `agent/AGENT.md` : instructions système.

## Déployer et tester

```bash
python scripts/deploy.py --uc uc0-expert-prisme --dry-run   # simulation
python scripts/deploy.py --uc uc0-expert-prisme             # crée ou met à jour l'agent, le publie
pytest tests/e2e/test_uc0_expert_prisme.py                  # questions réelles à l'agent
```

L'id de l'agent est enregistré dans `config.value.deployedAgents` du workspace : un redéploiement
met à jour le même agent, sans doublon.
