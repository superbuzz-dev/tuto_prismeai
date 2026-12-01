# M1 — Créer un workspace (0,5 h)

1 workspace « Formation Prisme.ai », qui contiendra tous les objets des modules suivants (M2 à M10 et le bonus).

- **A / Console** : créer le workspace (nom, description), inviter les membres et leur donner un rôle,
  faire le tour du workspace.
- **B / Code IDE** : créer le workspace par code, le retrouver depuis Python, ranger son identifiant dans le `.env`.

Livrable : le workspace créé et son identifiant lu depuis l'IDE.

Le SDK couvre Agent Factory (agents, conversations, outils…) et Storage (fichiers, bases) ; les workspaces
du Builder n'y sont pas : on appelle directement l'API REST, avec le même jeton et la même URL.

## Code : les appels de l'API, un par un

| Fichier | Appels |
|---|---|
| `lister_workspaces.py` | `GET /workspaces` : nom et identifiant ; écrit `WORKSPACE_ID` dans `.env` (`set_key`) |
| `creer_workspace.py` | `POST /workspaces {name, description}` s'il n'existe pas, vérifie qu'il est vide, écrit `WORKSPACE_ID` |

```bash
python M1/creer_workspace.py                                  # « Formation Prisme.ai_code »
python M1/creer_workspace.py "Mon workspace" "Ma description" # nom et description au choix
python M1/lister_workspaces.py                                # « Formation Prisme.ai » (créé en console)
python M1/lister_workspaces.py "Formation Prisme.ai_code"     # choisir le workspace des modules suivants
```

## Variante tech2 : le workspace décrit dans des fichiers

| Fichier | Rôle |
|---|---|
| `tech2/workspace/index.yml` | nom et description, au format d'un export de la console |
| `tech2/deployer.py` | met `workspace/` dans un zip et l'importe : `POST /workspaces/import` (création) ou `POST /workspaces/{id}/import` (mise à jour) |

```bash
python M1/tech2/deployer.py              # crée ou met à jour « Formation Prisme.ai_yml »
python M1/tech2/deployer.py --ecrire     # … et écrit son id dans .env
```

C'est le format d'export de la console (`POST /workspaces/{id}/versions/current/export`) : `index.yml`,
`automations/`, `pages/`, `imports/`, `security.yml`. Le même mécanisme peut donc déployer plus tard
automatisations et pages.

## Pièges (constatés sur l'instance Alten, 2026-11-25)

1. `POST /workspaces` n'accepte que `name` et `description` (un autre champ → 400).
2. L'archive doit avoir un dossier racine (`workspace/index.yml`) : `index.yml` à la racine du zip →
   « Workspace export does not contain any index.yml ».
3. Créations et imports sont limités en fréquence : 429, attendre `details.retryAfter` secondes.
4. `set_key` ajoute des guillemets simples autour de la valeur, ce que `load_dotenv` lit sans problème ;
   `.env` jamais commité.
