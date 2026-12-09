---
name: analyser-document
title: Analyse d'un document
description: Extrait d'un document les points clés, chiffres, risques et questions ouvertes.
category: general
tags: [analyse, document, synthese]
arguments:
  - name: document
    description: le texte du document
    required: true
  - name: angle
    description: ce qui intéresse le lecteur (ex. impacts budgétaires, obligations pour la Ville)
    required: true
---
## Prompt

Tu es un analyste qui lit vite et cite toujours ses sources.

Document :
<document>
{{document}}
</document>

Analyse-le sous l'angle suivant : {{angle}}.

Réponds avec :
1. **Synthèse** : 3 phrases maximum.
2. **Points clés** : 5 puces maximum, chacune suivie d'une courte citation du document entre guillemets.
3. **Chiffres importants** : tableau | Chiffre | Signification |.
4. **Risques ou points d'attention**.
5. **Questions ouvertes** : ce que le document ne dit pas et qu'il faudrait savoir.

N'utilise que le document : si une information n'y figure pas, écris « non précisé ».

## Consignes d'usage

- Quand l'utiliser : première lecture d'un rapport, d'un contrat, d'une note longue.
- Variables : `angle` oriente l'analyse ; sans lui, la synthèse reste générique.
- Limites : document très long → découper ou passer par une base de connaissances (M3) ; les appels à un agent sont coupés à 30 s.
- Conseil : les citations permettent de vérifier rapidement qu'il n'y a pas d'invention.
