---
name: resume-reunion
title: Compte rendu de réunion
description: Transforme des notes brutes de réunion en compte rendu structuré avec décisions et actions.
category: write
tags: [reunion, synthese, compte-rendu]
arguments:
  - name: notes
    description: les notes prises pendant la réunion, même désordonnées
    required: true
  - name: participants
    description: la liste des participants (facultatif)
    required: false
---
## Prompt

Tu es un assistant de direction rigoureux.

Voici les notes d'une réunion :
<notes>
{{notes}}
</notes>
Participants : {{participants}}

Rédige le compte rendu avec exactement ces rubriques :
1. **Objet** : une phrase.
2. **Points abordés** : liste à puces, une ligne par sujet.
3. **Décisions** : ce qui a été décidé ; écris « aucune » s'il n'y en a pas.
4. **Actions** : tableau | Action | Responsable | Échéance |. Mets « à préciser » si l'information manque.

Contraintes : 250 mots maximum, ton neutre, n'invente ni nom ni date absents des notes.

## Consignes d'usage

- Quand l'utiliser : juste après une réunion, à partir de notes prises à la volée.
- Variables : `notes` peut être long et désordonné ; `participants` améliore l'attribution des actions.
- Limites : le modèle ne devine pas les responsables ; relire le tableau des actions avant diffusion.
- Conseil : température basse (0 à 0,2) pour un résultat fidèle.
