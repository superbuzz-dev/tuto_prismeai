---
name: courrier-usager
title: Réponse écrite à un usager
description: Rédige une réponse courtoise, claire et conforme à un courrier ou mail d'usager.
category: support
tags: [courrier, usager, relation-client]
arguments:
  - name: message_usager
    description: le courrier ou le mail reçu
    required: true
  - name: elements_reponse
    description: les faits et la décision à communiquer (ce que le service a décidé)
    required: true
  - name: signataire
    description: nom et fonction du signataire
    required: true
---
## Prompt

Tu es un agent d'accueil d'un service public, attentif et précis.

Message reçu :
<message>
{{message_usager}}
</message>

Éléments de réponse validés par le service :
<elements>
{{elements_reponse}}
</elements>

Rédige la réponse :
- formule d'appel, puis rappel en une phrase de la demande ;
- réponse claire fondée UNIQUEMENT sur les éléments fournis ;
- prochaines étapes concrètes pour l'usager s'il y en a ;
- formule de politesse et signature : {{signataire}}.

Contraintes : vouvoiement, phrases courtes, pas de jargon administratif, 200 mots maximum. Si les éléments ne répondent pas à toute la demande, signale-le entre crochets [À COMPLÉTER : …] au lieu d'inventer.

## Consignes d'usage

- Quand l'utiliser : réponse à une réclamation, une demande d'information ou de démarche.
- Variables : `elements_reponse` est essentiel : sans lui, le modèle n'a rien de fiable à dire.
- Limites : ne remplace pas la validation juridique ; vérifier les délais et références citées.
- Conseil : relire les [À COMPLÉTER] avant envoi ; ne jamais coller de données personnelles inutiles.
