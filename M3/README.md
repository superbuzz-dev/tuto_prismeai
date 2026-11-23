# M3 — Agent simple + RAG Ville de Marseille (2,5 h)

1 knowledge base « marseille-demarches-usagers » (les 8 documents de `documents/` : 6 pages marseille.fr + 2 PDF) ;
1 agent simple « Démarches usagers » qui interroge cette base.
RAG construit uniquement avec les fonctions Prisme.ai : pas de découpage ni d'embedding maison.

- **A / Console** : créer la base, importer les 8 documents (réglages par défaut), relier à l'agent, 10 questions.
- **B / Code IDE** : interroger la base par l'API (recherche seule), puis via l'agent ; comparer sur 3 questions.

Livrable : une base indexée et un agent qui répond avec sources.
