# M12 — Use case M11 dans une page de la plateforme (hors plan)

Même analyse financière comparative qu'en M11, mais la page Streamlit est remplacée par une **page Builder**
hébergée par Prisme.ai. L'agent `M11_Analyste financier_code` et le webhook `M11_comparer_code` ne changent pas.

```
Page Builder (navigateur)                 Prisme.ai (workspace)
  2 fichiers .md/.txt déposés ─ upload ─► fichiers du workspace (URL)
  « Lancer l'analyse » ─ analyse-demandee ─► M12_analyser_code ─ lit les 2 URL
                                               └─► M11_comparer_code (appelé par son slug) ─► agent M11
  bloc résultat ◄──────── analyse-prete ─────┘   (« en cours… » puis l'analyse, au seul demandeur)
```

## Code

| Fichier | Rôle |
|---|---|
| `app/page.yml` | la page : bandeau HTML en dégradé, formulaire à deux dépôts de fichiers (`ui:widget: upload`), carte résultat ; mise en forme par la propriété `css` des blocs (`:block …`) |
| `app/analyser.yml` | l'automatisation sur `analyse-demandee` : message d'attente, `fetch` des deux fichiers, appel de `M11_comparer_code` comme une instruction, `analyse-prete` |
| `deployer.py` | vérifie que M11 est déployé, pousse l'automatisation et la page, rend la page publique, affiche son URL |
| `documents/` | deux rapports annuels d'exemple (Savonnerie du Panier, société fictive, 2024 et 2025) |

```bash
python M11/creer_agent.py        # si M11 n'est pas déjà déployé
python M11/creer_webhook.py
python M12/deployer.py           # relancer après chaque modification de app/*.yml, puis recharger la page
```

Puis ouvrir l'URL affichée, déposer les deux fichiers de `M12/documents/` (ou de `M11/documents/`), cliquer
« Lancer l'analyse » : « Analyse en cours… » s'affiche, puis l'analyse (~15 s).

Exercices IDE : changer les couleurs du dégradé (`linear-gradient` du premier bloc), le texte du bandeau ou le
libellé du bouton dans `app/page.yml`, relancer `deployer.py`, recharger la page.

## M11 ou M12 ?

| | M11 (Streamlit) | M12 (page Builder) |
|---|---|---|
| Hébergement | poste local / serveur Python | la plateforme (URL `*.pages.…`) |
| Lien page ↔ Prisme.ai | appel HTTP du webhook | événements du workspace |
| PDF | oui (`pypdf` côté Python) | non : aucun bloc n'extrait le texte d'un PDF |
| Code | Python | YAML (DSUL + blocs) |

## Pièges (constatés sur l'instance Alten, 2026-12-01)

1. **Le widget `upload` envoie le fichier au workspace** et le formulaire transmet son **URL**
   (`{API}/v2/files/{workspaceId}/{id}.{nom du fichier}`) : l'automatisation lit le texte avec un `fetch` sur cette URL.
   Les fichiers restent dans le workspace (stockage) : à purger de temps en temps.
2. **Une automatisation se rappelle par son slug** comme une instruction (`- M11_comparer_code: {body: …, output: resultat}`) :
   pas de requête HTTP, pas de clé API en plus, M11 garde la sienne.
3. **PDF non pris en charge** : le `fetch` d'un PDF renvoie du binaire, pas du texte. Pour les PDF, rester sur M11
   ou passer à une application React hébergée (extraction du texte dans le navigateur).
4. **Réponse au seul demandeur** : `emit` avec `target: {sessionId: '{{source.sessionId}}'}` (comme dans le bonus).
5. **Mise en forme** : chaque bloc accepte `css`, où `:block` désigne le bloc lui-même ; le `RichText` avec
   `markdown: false` accepte du HTML. Le bouton du formulaire se stylise avec `!important` (styles par défaut de la plateforme).
6. La page est publique, comme le webhook de M11 : quiconque a l'URL peut lancer une analyse.
