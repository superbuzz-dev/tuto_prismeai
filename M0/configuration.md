# M0 — Configurer son poste

Objectif : ouvrir le projet dans son IDE, avec le bon interpréteur Python, et lancer
`M0/tester_connexion.py` sans erreur.

Commun aux deux IDE (une fois, dans un terminal à la racine du projet) :

Linux / macOS :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env    # remplir PRISMEAI_API_URL (…/v2) et PRISMEAI_ACCESS_TOKEN
```

Windows (PowerShell) :

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
copy .env.example .env  # remplir PRISMEAI_API_URL (…/v2) et PRISMEAI_ACCESS_TOKEN
```

Le jeton se crée dans le studio : **Paramètres › Jetons d'accès**. Le fichier `.env` n'est jamais commité.

---

## VS Code

1. **Extensions** : installer *Python* et *Python Debugger* (Microsoft).
2. **Ouvrir le dossier** : *Fichier › Ouvrir le dossier…* → la racine `tuto_prismeai/` (pas `M0/`).
3. **Interpréteur** : `Ctrl+Maj+P` › *Python: Select Interpreter* → `./.venv/bin/python`
   (Windows : `.venv\Scripts\python.exe`). Il apparaît en bas à droite de la barre d'état.
4. **Terminal intégré** (`` Ctrl+` ``) : le venv s'y active tout seul ; sinon `source .venv/bin/activate`.
5. **Lancer** : ouvrir `M0/tester_connexion.py`, puis ▷ *Run Python File* (en haut à droite).
6. **Déboguer** : clic dans la marge (ou `F9`) pour poser un point d'arrêt, puis `F5` ›
   *Python Debugger: Current File*. Inspecter les variables dans le panneau *Variables*.

Pour lancer les scripts depuis la racine (chemins relatifs, `.env`), ajouter `.vscode/launch.json` :

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Script courant (racine du projet)",
      "type": "debugpy",
      "request": "launch",
      "program": "${file}",
      "cwd": "${workspaceFolder}",
      "envFile": "${workspaceFolder}/.env",
      "console": "integratedTerminal"
    }
  ]
}
```

## PyCharm

1. **Ouvrir le projet** : *File › Open…* → la racine `tuto_prismeai/`.
2. **Interpréteur** : *Settings › Project › Python Interpreter › Add Interpreter › Add Local Interpreter*
   → *Virtualenv Environment* › *Existing* → `.venv/bin/python` (Windows : `.venv\Scripts\python.exe`).
   PyCharm le détecte souvent seul à l'ouverture : accepter la proposition.
3. **Dépendances** : si un import est souligné en rouge, lancer `pip install -e .` dans le terminal
   intégré (*View › Tool Windows › Terminal*), qui utilise le venv du projet.
4. **Lancer** : clic droit sur `M0/tester_connexion.py` › *Run 'tester_connexion'*.
5. **Répertoire de travail** : *Run › Edit Configurations… › Edit configuration templates › Python*
   → *Working directory* = la racine du projet (vaut pour toutes les nouvelles configurations).
   Le `.env` est lu par `python-dotenv` dans les scripts : aucun plugin nécessaire.
6. **Déboguer** : clic dans la marge pour poser un point d'arrêt, puis l'icône 🐞 *Debug*.
   Inspecter les variables dans l'onglet *Debugger › Variables*.

---

## Vérification

Depuis la racine du projet (`tuto_prismeai/`), dans un terminal :

| Système | venv activé | sans activer le venv |
|---|---|---|
| Linux / macOS | `python M0/tester_connexion.py` | `.venv/bin/python M0/tester_connexion.py` |
| Windows (PowerShell / cmd) | `python M0\tester_connexion.py` | `.venv\Scripts\python.exe M0\tester_connexion.py` |

Activer le venv : `source .venv/bin/activate` (Linux / macOS), `.venv\Scripts\Activate.ps1` (PowerShell)
ou `.venv\Scripts\activate.bat` (cmd). Si PowerShell refuse le script d'activation :
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Résultat attendu :

```
Test de connexion à Prisme.ai

  [OK]    .env lu, API = https://api.prisme-dev.alten.ai/v2
  [OK]    API joignable (HTTP 200)
  [OK]    jeton accepté : connecté en tant que prenom.nom@…
  [OK]    SDK opérationnel : 3 agent(s) visible(s)

Poste prêt pour la formation.
```

En cas d'échec, le script indique l'étape fautive (`.env`, réseau, jeton, SDK) et quoi corriger.
