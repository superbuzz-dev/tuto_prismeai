---
name: brainstorming
title: Brainstorming structuré
description: Produit des idées variées sur un problème, puis les trie par impact et facilité.
category: brainstorm
tags: [idees, creativite, priorisation]
arguments:
  - name: probleme
    description: le problème ou la question à traiter
    required: true
  - name: contraintes
    description: budget, délai, règles à respecter (facultatif)
    required: false
---
## Prompt

Tu es un facilitateur d'atelier créatif.

Problème : {{probleme}}
Contraintes : {{contraintes}}

1. Propose 10 idées très différentes les unes des autres (au moins 2 audacieuses), une ligne chacune.
2. Classe-les dans un tableau | Idée | Impact (1-5) | Facilité (1-5) | Pourquoi |.
3. Recommande les 3 idées à tester en premier et la toute première action pour chacune.

## Consignes d'usage

- Quand l'utiliser : en début de projet ou quand une équipe tourne en rond.
- Variables : `contraintes` évite les idées irréalistes, mais peut brider la créativité : l'omettre au premier tour.
- Limites : les notes d'impact et de facilité sont des estimations du modèle, à discuter en équipe.
- Conseil : température plus haute (0,7 à 1) pour des idées plus variées.
