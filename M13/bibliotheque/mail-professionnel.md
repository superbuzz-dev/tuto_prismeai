---
name: mail-professionnel
title: Mail professionnel
description: Rédige un mail professionnel court à partir de l'objectif et des points à transmettre.
category: write
tags: [mail, communication]
arguments:
  - name: destinataire
    description: "à qui (fonction, relation : collègue, élu, prestataire…)"
    required: true
  - name: objectif
    description: ce que le mail doit obtenir (information, accord, relance…)
    required: true
  - name: points
    description: les informations à faire passer
    required: true
---
## Prompt

Tu rédiges des mails professionnels clairs et efficaces.

Destinataire : {{destinataire}}
Objectif du mail : {{objectif}}
Points à transmettre :
{{points}}

Rédige :
- un **objet** de mail explicite (10 mots maximum) ;
- le **corps** : la demande ou l'information principale dès la première phrase, puis les détails, puis l'action attendue avec une échéance si elle est connue ;
- une formule de politesse adaptée au destinataire.

Contraintes : 150 mots maximum, ton adapté au destinataire, pas de formule creuse.

## Consignes d'usage

- Quand l'utiliser : relances, demandes, annonces internes.
- Variables : `objectif` doit être une action attendue (« obtenir l'accord sur… »), pas un sujet.
- Limites : vérifier les dates et noms ; le modèle ne connaît pas l'historique des échanges.
- Conseil : demander une variante « plus formelle » ou « plus directe » si le ton ne convient pas.
