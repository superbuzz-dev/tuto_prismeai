# M13 — Bibliothèque de prompts (hors plan)

Un agent « atelier » aide à transformer une **intention** (« je dois répondre à des réclamations d'usagers ») en
**prompt clair, réutilisable et adapté à la tâche**, accompagné de ses **consignes d'usage**. Les prompts validés
sont rangés dans la **Prompt Library** de la plateforme, que l'agent consulte avant d'en créer un nouveau.

```
 vous ── intention ──► atelier.py ──► agent M13_Atelier de prompts_code (Haiku, instructions.md)
                          │              │ 1. questions si l'intention est floue
                          │              │ 2. liste la bibliothèque ──► outil MCP prompt_library (lecture)
                          │              │ 3. réutilise un prompt existant, ou rédige une fiche
                          │◄─ fiche ─────┘
                          ▼
        M13/bibliotheque/<name>.md  (relue, versionnée dans git)
                          │
          publier_bibliotheque.py ──► Prompt Library (REST, rangée PAR AGENT) ──► relue par l'agent
```

Les fichiers de `bibliotheque/` sont la référence : on les relit et on les fait évoluer dans git ; la plateforme
n'en est qu'une copie. L'agent **n'écrit jamais** dans la bibliothèque : un humain valide chaque fiche.

## Code

| Fichier | Rôle |
|---|---|
| `instructions.md` | le prompt de l'agent : méthode (comprendre → chercher l'existant → rédiger → livrer la fiche), format de la fiche, règles |
| `creer_agent.py` | crée (ou met à jour) et publie l'agent, et lui ajoute l'outil MCP de la Prompt Library limité à SA bibliothèque (`?agent_id=`) |
| `bibliotheque/*.md` | les fiches : en-tête YAML (name, title, description, category, tags, arguments), `## Prompt`, `## Consignes d'usage` |
| `publier_bibliotheque.py` | pousse les fiches dans la Prompt Library (crée ou met à jour) ; signale les prompts qui ne sont plus dans le dossier |
| `voir_bibliotheque.py` | affiche la bibliothèque telle qu'elle est sur la plateforme : la liste, ou un prompt en entier (`python M13/voir_bibliotheque.py revue-code`) |
| `atelier.py` | le dialogue dans le terminal (conversation sur plusieurs tours) ; quand l'agent livre une fiche, propose de l'enregistrer dans `bibliotheque/` |

```bash
python M13/creer_agent.py
python M13/publier_bibliotheque.py     # les 9 fiches de départ
python M13/voir_bibliotheque.py        # vérifier ce qui est sur la plateforme
python M13/atelier.py                  # décrire une intention ; « o » pour enregistrer la fiche proposée
python M13/publier_bibliotheque.py     # après relecture de la nouvelle fiche
```

Bibliothèque de départ : compte rendu de réunion, réponse à un usager, mail professionnel, FAQ à partir d'un texte,
analyse de document, explication d'une notion, brainstorming, revue de code, et `note-hebdo-signalements-voirie`
(produite par l'agent lui-même pendant les tests, à titre d'exemple).

## Une fiche

```markdown
---
name: resume-reunion                 # identifiant unique (minuscules, tirets)
title: Compte rendu de réunion
description: Transforme des notes brutes en compte rendu…
category: write                      # liste FIXE : write, learn, code, coach, brainstorm, sales, support, marketing, engineering, general
tags: [reunion, synthese]
arguments:                           # les {{variables}} du prompt
  - name: notes
    description: les notes prises pendant la réunion
    required: true
---
## Prompt
Tu es un assistant de direction rigoureux. … {{notes}} …

## Consignes d'usage
- Quand l'utiliser : … - Variables : … - Limites : … - Conseil : …
```

Ce qui fait un bon prompt (grille appliquée par l'agent) : **rôle**, **contexte**, **tâche** en verbes d'action,
**contraintes** (ton, longueur, interdits), **format de sortie** exact, exemple facultatif ; tout ce qui change
d'une fois sur l'autre devient une `{{variable}}` ; ce qui dépend de l'utilisateur n'est jamais inventé.

## Pièges (constatés sur l'instance Alten, 2026-12-09)

0. **Ce n'est pas une Collection** : la bibliothèque est dans la Prompt Library (workspace système `prompt-library`),
   sans écran dans la console (ni dans Collections, ni dans la fiche de l'agent). Pour la voir : les fichiers
   `bibliotheque/*.md`, `voir_bibliotheque.py`, ou demander à l'agent « liste ta bibliothèque ».

1. **La Prompt Library est rangée par agent** : `agent_id` est obligatoire partout (création, lecture, liste, MCP).
   Pour l'outil de l'agent, on le met dans l'URL du serveur MCP (`…/slug:prompt-library/webhooks/mcp?agent_id=…`) :
   le modèle ne connaît pas son propre id. Supprimer l'agent laisse ses prompts orphelins sur la plateforme.
2. **La recherche par mots-clés (`query`) ne renvoie jamais rien**, même avec le nom exact. Ce qui marche : lister
   (sans argument, ou par `category`) puis lire par `name`. D'où la consigne « n'utilise pas `query` » dans le prompt.
3. **Textes par langue** : `title`, `description`, `content` envoyés en simple chaîne sont rangés en `{"en": …}` ;
   on envoie `{"fr": …}`, et l'agent passe `lang: "fr"`.
4. **Pas de champ pour les consignes d'usage** (un champ inconnu comme `usage` est ignoré sans erreur) : le script
   les ajoute à la `description`, que l'agent voit en listant la bibliothèque.
5. **Artefacts** : un long bloc d'une réponse d'agent (ici souvent la fiche) peut être sorti du texte par la plateforme
   et remplacé par `<pr-artifact id="art_…" />` ; le contenu se lit par `client.artifacts.get(id)["content"]`.
   Pas systématique : `atelier.py` gère les deux cas.
6. **YAML** : une valeur contenant « : » casse l'en-tête si elle n'est pas entre guillemets (le prompt de l'agent l'exige).
7. `prompts/get` (MCP) ne remplace pas les `{{variables}}` par les arguments : c'est à l'utilisateur de les remplir.
8. Appels à l'agent coupés à 30 s (voir M11) : Haiku ; une fiche prend ~15-25 s.
