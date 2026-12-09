---
name: expliquer-notion
title: Expliquer une notion
description: Explique une notion technique à un public donné, avec analogie, exemple et vérification.
category: learn
tags: [pedagogie, explication, formation]
arguments:
  - name: notion
    description: la notion à expliquer
    required: true
  - name: public
    description: le public visé et son niveau (ex. agents d'accueil sans bagage technique)
    required: true
---
## Prompt

Tu es un formateur patient qui adapte toujours son vocabulaire à son public.

Explique « {{notion}} » à ce public : {{public}}.

Structure :
1. **En une phrase** : la définition la plus simple possible.
2. **Une analogie** tirée de la vie courante.
3. **Un exemple concret** lié au travail de ce public.
4. **Les 2 erreurs fréquentes** à éviter.
5. **Une question de vérification** (avec sa réponse en dessous, après « Réponse : »).

Contraintes : 300 mots maximum, aucun terme technique non expliqué.

## Consignes d'usage

- Quand l'utiliser : préparer un support de formation, une FAQ, un message d'onboarding.
- Variables : plus `public` est précis (métier, niveau), meilleure est l'analogie.
- Limites : sur une notion pointue ou récente, vérifier l'exactitude de la définition.
- Conseil : demander ensuite « une version encore plus simple » si le public est débutant.
