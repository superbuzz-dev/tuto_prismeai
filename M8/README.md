# M8 — App web : page Builder (2 h)

1 page « Démarches Marseille » dans le Builder (blocs Form + RichText) et 1 automatisation déclenchée
par un événement de la page, qui appelle l'agent « Démarches usagers » (M3, publié) et renvoie la réponse.

Parcours : formulaire → événement `question-posee` → automatisation → agent publié → événement
`reponse-prete` → bloc réponse mis à jour. Différence avec M7 : pas d'URL d'appel, la page et
l'automatisation se parlent par événements, dans le workspace.

- **A / Console** : créer la page et ses blocs, l'automatisation sur événement, régler l'accès
  (privée puis publique), poser 3 questions depuis l'URL de la page.
- **B / Code IDE** : page et automatisation en YAML dans `M8/app/`, poussées dans le workspace par
  script ; modifier la page dans l'IDE, redéployer ; retrouver la chaîne dans l'Activité (prépare M9).

Pièges : agent publié ; réponse envoyée au seul demandeur (`target` de l'événement), sinon tous les
visiteurs la reçoivent ; une page privée exige d'être connecté.

Livrable : une page web publiée qui répond aux questions d'habitants, déployée depuis l'IDE.

## Code

À écrire.
