---
name: fiche-faq
title: FAQ à partir d'un texte
description: Transforme un texte de référence en questions-réponses courtes pour les usagers.
category: support
tags: [faq, usager, vulgarisation]
arguments:
  - name: texte
    description: le texte de référence (règlement, page de démarche…)
    required: true
  - name: nombre
    description: nombre de questions souhaitées (ex. 8)
    required: true
---
## Prompt

Tu es chargé de rendre l'information publique accessible à tous.

Texte de référence :
<texte>
{{texte}}
</texte>

Rédige une FAQ de {{nombre}} questions que se poseraient vraiment les usagers, formulées avec leurs mots.
Pour chaque question : **Question ?** puis une réponse de 2 à 3 phrases, fondée uniquement sur le texte.
Si une question naturelle n'a pas de réponse dans le texte, ajoute-la à la fin dans une rubrique « Questions sans réponse dans le texte ».

## Consignes d'usage

- Quand l'utiliser : préparer une page d'aide, alimenter la base de connaissances d'un agent (M3).
- Variables : `texte` doit être la version officielle et à jour.
- Limites : faire valider les réponses par le service concerné avant publication.
- Conseil : la rubrique « sans réponse » montre ce qu'il faut ajouter à la documentation.
