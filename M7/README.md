# M7 — Automatisation (webhook) (2,5 h)

curl ou page HTML → automatisation (webhook) → agent simple publié → source(s) → réponse JSON.
Sources au choix : collection Collections (MCP), collection app store, RAG Ville de Marseille.

- **A / Console** : créer l'automatisation (webhook), appeler l'agent (sendMessage), tester en curl puis en HTML.
- **B / Code IDE** : appeler l'automatisation (webhook) depuis Python, gérer les erreurs ; changer de source sans toucher à l'appelant.

Livrable : une question posée en curl et en HTML qui revient avec la bonne réponse.

## Code

| Fichier | Rôle |
|---|---|
| `automatisation/demander.yml` | l'automatisation (webhook) en DSUL : question → agent (`config.agentId`) → JSON |
| `deployer.py` | pousse l'automatisation, choisit l'agent appelé (`--agent`) |
| `appeler.py` | appel Python avec gestion des erreurs |
| `requetes.http`, `page.html` | appel depuis l'IDE et depuis un navigateur |

```bash
python M7/deployer.py                                   # source = RAG (agent M3)
python M7/appeler.py "Comment inscrire mon enfant à la cantine ?"
python M7/deployer.py --agent "Équipements municipaux"  # autre source, même appelant
```
