# M5 — Agent simple + Collection (serveur MCP) (2 h)

1 collection du produit Collections (ex. « équipements municipaux » : nom, arrondissement, horaires) ;
1 agent simple relié à son serveur MCP, avec le guardrail **Action Approval** sur les outils d'écriture
(il lit librement, chaque écriture attend une validation humaine).

- **A / Console** : créer la collection, importer un CSV, URL MCP + clé API (lecture seule, puis écriture), Custom MCP Server,
  puis Action Approval : approuver, puis refuser une écriture.
- **B / Code IDE** : lire/écrire par l'API REST, puis appeler le serveur MCP en direct (`tools/list`, `tools/call`) ;
  noms des outils d'écriture → motifs d'Action Approval.

Livrable : un agent qui lit librement et n'écrit dans la collection qu'après validation humaine.

## Code

```bash
python M5/collection.py            # crée la collection, importe donnees/equipements.csv, lit (COLLECTION_ID → .env)
python M5/collection.py --ajouter  # écriture REST
python M5/mcp_direct.py            # JSON-RPC : initialize, tools/list, tools/call
python M5/deployer.py              # agent relié au serveur MCP (COLLECTION_API_KEY dans .env)
```
