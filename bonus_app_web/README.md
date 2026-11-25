# Bonus — App web : page Builder (hors plan, 2 h)

1 page « Démarches Marseille » dans le Builder (blocs Form + RichText) et 1 automatisation déclenchée
par un événement de la page, qui appelle l'agent publié et renvoie la réponse.

Parcours : formulaire → événement `question-posee` → automatisation → agent publié → événement
`reponse-prete` → bloc réponse mis à jour. Différence avec M8 (webhook) : pas d'URL d'appel, la page et
l'automatisation se parlent par événements, dans le workspace.

- **A / Console** : créer la page et ses blocs, l'automatisation sur événement, régler l'accès
  (privée puis publique), poser 3 questions depuis l'URL de la page.
- **B / Code IDE** : page et automatisation en YAML dans `bonus_app_web/app/`, poussées dans le workspace par
  script ; modifier la page dans l'IDE, redéployer ; retrouver la chaîne dans les événements (prépare M9).

Livrable : une page web publiée qui répond aux questions d'habitants, déployée depuis l'IDE.

Le module est indépendant : sa base `Bonus_rag_vdm_code` (les 8 documents de `M3/documents`), son agent publié
`Bonus_Démarches_code`, l'automatisation `Bonus_repondre_code` et la page `Bonus_demarches_code`.

## Code

| Fichier | Rôle |
|---|---|
| `creer_agent.py` | la base et l'agent publié `Bonus_Démarches_code` |
| `app/page.yml` | la page : un RichText d'accueil, un Form qui émet `question-posee`, un RichText mis à jour par `reponse-prete` |
| `app/repondre.yml` | l'automatisation sur l'événement `question-posee` : agent → `reponse-prete`, envoyé au seul demandeur |
| `deployer.py` | clé API de l'agent → secret du workspace, pousse l'automatisation et la page, rend la page publique, affiche son URL |
| `tester.py` | émet `question-posee` sans navigateur, puis affiche la chaîne d'événements (même `correlationId`) et la réponse |

```bash
python bonus_app_web/creer_agent.py
python bonus_app_web/deployer.py            # relancer après chaque modification de app/*.yml, puis recharger la page
python bonus_app_web/tester.py "Comment inscrire mon enfant à la cantine ?"
```

Exercice IDE : dans `app/page.yml`, changer le titre, le texte d'aide ou la question d'exemple, relancer
`deployer.py`, recharger la page.

## Pièges (constatés sur l'instance Alten, 2026-11-25)

1. **Renvoyer la réponse au seul demandeur** : `emit` avec `target: {sessionId: '{{source.sessionId}}'}`.
   Sans `target`, tous les visiteurs ouverts sur la page reçoivent la réponse.
2. **La page publique n'a pas de jeton à transmettre à l'agent** : comme en M8 (webhook), une clé API de l'agent dans un
   secret, lue via la config (`config.X = '{{secret.X}}'`), en-tête `x-prismeai-api-key`.
3. **Les pages s'adressent par leur slug** (`/workspaces/{id}/pages/{slug}`) mais **se partagent par leur id**
   (`POST /pages/{id}/permissions`, `{target: {public: true}, permissions: {policies: {read: true}}}`).
   Page privée : supprimer ce partage, le visiteur doit alors se connecter.
4. URL de la page : `https://<slug du workspace>.pages.<domaine>/fr/<slug de la page>` (le slug du workspace
   n'est pas son id).
5. Filtrer les événements par chaîne : paramètre `source.correlationId` (`correlationId` seul est ignoré).
6. La réponse de l'agent arrive en quelques secondes : un premier `reponse-prete` (« Recherche… ») fait patienter.
