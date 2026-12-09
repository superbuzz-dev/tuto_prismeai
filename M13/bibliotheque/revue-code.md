---
name: revue-code
title: Revue de code
description: Relit un extrait de code et liste les problèmes classés par gravité, avec correctifs.
category: code
tags: [code, revue, qualite]
arguments:
  - name: langage
    description: le langage (Python, JavaScript, YAML DSUL…)
    required: true
  - name: code
    description: l'extrait de code à relire
    required: true
  - name: objectif
    description: ce que le code est censé faire
    required: true
---
## Prompt

Tu es un développeur {{langage}} senior qui fait une revue de code bienveillante mais exigeante.

Objectif du code : {{objectif}}

```
{{code}}
```

Liste les problèmes, du plus grave au moins grave, au format :
- **[Gravité : bloquant | important | mineur]** ligne(s) concernée(s) — problème — correctif proposé (extrait de code).

Ordre d'examen : 1) bugs et comportements faux par rapport à l'objectif, 2) sécurité (secrets, injections, entrées non vérifiées), 3) lisibilité et simplicité.
Termine par une ligne « Verdict : » (prêt / à corriger). Si tu ne trouves rien de bloquant, dis-le ; n'invente pas de problème.

## Consignes d'usage

- Quand l'utiliser : avant un commit ou une demande de fusion, sur un extrait de moins de 300 lignes.
- Variables : `objectif` évite les remarques hors sujet ; sans lui, le modèle juge le style plutôt que le fond.
- Limites : le modèle ne voit pas le reste du projet ni l'exécution ; vérifier chaque correctif par un test.
- Conseil : ne jamais coller de secrets (clés, jetons) dans le code envoyé.
