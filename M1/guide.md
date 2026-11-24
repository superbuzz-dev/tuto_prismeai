# M1 — Créer un workspace

Objectif : disposer du workspace de la formation et mettre son identifiant dans `.env`
(`WORKSPACE_ID`), réutilisé par tous les scripts de M2 à M8.

Prérequis : M0 terminé (`python M0/tester_connexion.py` tout en `[OK]`).

## Deux workspaces, un par partie

| Partie | Nom du workspace | Créé par |
|---|---|---|
| A / Console | `Formation Prisme.ai` | à la main, dans le studio |
| B / Code IDE | `Formation Prisme.ai_code` | le script `M1/workspace.py --creer` |

Le suffixe `_code` signale ce qui a été créé par programme. Les deux noms commencent pareil :
ils se suivent dans la liste triée et se comparent facilement. La même convention vaut pour
les objets des modules suivants (agents, bases, collections).

---

## Un workspace de base, vide

On crée un **workspace de base vide** : aucune automatisation, aucune page, aucune app installée.
Chaque brique sera ajoutée par le module qui l'utilise (agents M2 → M6, automatisation M7,
page web M8).

À la création dans la console, le studio propose de partir d'un **modèle de départ** qui crée
des éléments en même temps que le workspace :

| Modèle | Ce qu'il prépare | Module de la formation |
|---|---|---|
| Serveur MCP | des outils exposés aux agents IA | M5 |
| API & webhooks | des points d'entrée HTTP | M7 |
| Automatisation | des tâches planifiées ou déclenchées par un événement | M7, M9 |
| App web | des pages (interfaces, portails) | M8 |
| Agent | un assistant branché sur des outils | M2 → M6 |

Pour la formation, choisir **Vide**. Ces modèles ne débloquent rien : un workspace vide peut
recevoir les mêmes briques plus tard.

Côté code, `POST /workspaces` crée toujours un workspace vide. Le script affiche le contenu du
workspace retenu, ce qui permet de le vérifier.

---

## A / Console (15 min)

1. Studio › **Workspaces** › **Créer un workspace**, choisir **Vide**.
2. Nom : `Formation Prisme.ai` ; description : `Formation Prisme.ai pour développeurs (M1 → M10)`.
3. **Paramètres › Partage** : inviter les membres et leur donner un rôle (éditeur, lecteur…).
4. Faire le tour : agents, automatisations, apps installées, paramètres.
5. Repérer l'identifiant du workspace dans l'URL du studio (`…/workspaces/<id>/…`).

## B / Code IDE (15 min)

Le SDK Python couvre les produits (agents, Knowledges…), pas les workspaces : le script
appelle directement l'API REST (`GET /workspaces`, `POST /workspaces`) avec `httpx`.

### 0. Version la plus courte : `workspace_base.py`

Une vingtaine de lignes pour voir l'essentiel : un client `httpx` authentifié par le jeton,
un `GET /workspaces` pour éviter un doublon, un `POST /workspaces` avec le seul nom.

| Système | Commande |
|---|---|
| Linux / macOS | `python M1/workspace_base.py` |
| Windows | `python M1\workspace_base.py` |

```
Workspace créé : 2LhwF77 Formation Prisme.ai_code
```

`workspace.py` reprend la même chose avec les options (lister, écrire dans `.env`, supprimer)
et l'affichage du contenu.

### 1. Lister ses workspaces

| Système | Commande |
|---|---|
| Linux / macOS | `python M1/workspace.py` |
| Windows | `python M1\workspace.py` |

Les deux workspaces de la formation sont repérés par `← console` et `← code`.

### 2. Créer le workspace par code et l'écrire dans `.env`

| Système | Commande |
|---|---|
| Linux / macOS | `python M1/workspace.py --creer --ecrire` |
| Windows | `python M1\workspace.py --creer --ecrire` |

```
Workspace créé : 2LhwF77  Formation Prisme.ai_code

Workspace retenu : « Formation Prisme.ai_code »  WORKSPACE_ID=2LhwF77
  0 automatisation(s)
  0 page(s)
  0 app(s) installée(s)
écrit dans .env
```

Le workspace est vide : seuls un nom et une description sont envoyés à l'API.

Sans risque de doublon : relancé, le script retrouve le workspace existant au lieu d'en créer un autre.

### 3. Choisir le workspace utilisé par les modules suivants

`WORKSPACE_ID` ne contient qu'un identifiant : la dernière commande `--ecrire` l'emporte.

| Pour travailler dans… | Commande (Linux / macOS ; sous Windows, `M1\workspace.py`) |
|---|---|
| le workspace console | `python M1/workspace.py --ecrire` |
| le workspace code | `python M1/workspace.py --code --ecrire` |

### 4. Supprimer le workspace créé par code

| Système | Commande |
|---|---|
| Linux / macOS | `python M1/workspace.py --supprimer` |
| Windows | `python M1\workspace.py --supprimer` |

```
Supprimer définitivement « Formation Prisme.ai_code » (2LhwF77) et tout son contenu ? [oui/non] oui
Workspace supprimé : 2LhwF77
WORKSPACE_ID vidé dans .env
```

- Ne touche **que** `Formation Prisme.ai_code`, jamais le workspace console.
- Demande une confirmation : taper `oui` en toutes lettres, toute autre réponse annule.
- Supprime aussi tout ce que le workspace contient (automatisations, apps installées…) : irréversible.
- Si `WORKSPACE_ID` pointait sur ce workspace, il est vidé dans `.env`.

Pour refaire l'exercice : `--supprimer`, puis `--creer --ecrire`.

### Options du script

| Option | Effet |
|---|---|
| *(aucune)* | liste les workspaces, cherche `Formation Prisme.ai` |
| `--code` | cherche `Formation Prisme.ai_code` à la place |
| `--creer` | crée `Formation Prisme.ai_code` s'il n'existe pas (implique `--code`) |
| `--ecrire` | écrit `WORKSPACE_ID=<id>` dans `.env` (remplace la ligne existante) |
| `--supprimer` | supprime `Formation Prisme.ai_code` après confirmation (seul, sans `--creer` ni `--ecrire`) |

### Déboguer

Poser un point d'arrêt sur la ligne `ws = next(…)` (VS Code : `F9` puis `F5` ; PyCharm : clic
dans la marge puis 🐞) et inspecter `workspaces` : chaque élément est un dictionnaire
(`id`, `name`, `description`, `slug`…).

---

## Vérification

```bash
grep WORKSPACE_ID .env                 # Linux / macOS
findstr WORKSPACE_ID .env              # Windows
```

Livrable : le workspace créé et son identifiant lu depuis l'IDE.

| Symptôme | Cause / correction |
|---|---|
| `« Formation Prisme.ai » introuvable` | workspace console pas encore créé (partie A), ou nom différent (majuscules, espaces) |
| `« Formation Prisme.ai_code » introuvable` | relancer avec `--creer` |
| `KeyError: 'PRISMEAI_API_URL'` | `.env` absent ou vide : revoir M0 |
| `HTTPStatusError 401` | jeton expiré : en recréer un, puis `python M0/tester_connexion.py` |
