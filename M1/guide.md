# M1 — Créer un workspace

Objectif : disposer du workspace de la formation et mettre son identifiant dans `.env`
(`WORKSPACE_ID`), réutilisé par tous les scripts de M2 à M7.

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

## A / Console (15 min)

1. Studio › **Workspaces** › **Créer un workspace**.
2. Nom : `Formation Prisme.ai` ; description : `Formation Prisme.ai pour développeurs (M1 → M9)`.
3. **Paramètres › Partage** : inviter les membres et leur donner un rôle (éditeur, lecteur…).
4. Faire le tour : agents, automatisations, apps installées, paramètres.
5. Repérer l'identifiant du workspace dans l'URL du studio (`…/workspaces/<id>/…`).

## B / Code IDE (15 min)

Le SDK Python couvre les produits (agents, Knowledges…), pas les workspaces : le script
appelle directement l'API REST (`GET /workspaces`, `POST /workspaces`) avec `httpx`.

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
écrit dans .env
```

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
