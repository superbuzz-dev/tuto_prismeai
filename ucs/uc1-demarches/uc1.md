# UC1 — Démarches usagers (RAG)

Agent grand public qui répond aux habitants sur les démarches de la Ville de Marseille (identité,
état civil, élections, école, cantine, périscolaire, subventions aux associations, Pause Fraîcheur)
**uniquement** à partir de 8 documents officiels, en citant la source. Il répond, il n'agit pas :
le signalement est l'UC2.

## Composants

| Brique | UC1 |
|---|---|
| Agent | « Marseille - Démarches usagers », profil `agent_light` (peut relancer une recherche), température 0, publié |
| Prompt | `agent/AGENT.md` : répondre seulement depuis les documents, citer la source, dire « je ne sais pas » sinon |
| Mémoire | section `memoire` : travail + session, **pas de long terme** (agent grand public : rien ne survit à la conversation) |
| RAG | base Knowledges « Marseille - Démarches usagers (UC1) », clé `uc1-demarches`, embeddings `text-embedding-3-large`, 1 fichier = 1 chunk |
| Outil | `file_search` nommé `demarches_marseille`, 6 résultats max |
| Données | aucune collection |
| Workspace | rien de spécifique ; l'id de la base est dans `config.value.knowledgeBases.uc1-demarches` |

## Garde-fous

| Garde-fou | Moment | Réglage |
|---|---|---|
| `injection-detect` | entrée | sensibilité haute |
| `pii-detect` | entrée | regex, masquage (email, téléphone, n° sécu, carte bancaire) |
| `topic-guard` | entrée | sujets autorisés = démarches de la Ville ; hors sujet → réponse polie |
| `hallucination-check` | sortie | sources exigées, seuil 0,7 |
| `toxicity-check` | sortie | seuil 0,7, régénération |

## Fichiers

- `rag/sources.yml` : registre des 8 documents (URL, date de publication, date de récupération, sha256).
- `rag/raw/` : documents d'origine. `rag/build/` : produits intermédiaires (non versionnés).
- `rag/rag.yml` : tous les réglages du pipeline (tailles de chunk, modèles, base, recherche).
- `rag/data_model.yml` : métadonnées attendues par chunk (type de document, public, thèmes…).
- `rag/eval/questions.jsonl` : jeu de questions avec réponses attendues, dont des questions hors corpus.

## Pipeline (`pipeline/`)

| Script | Rôle |
|---|---|
| `convert.py` | PDF/HTML → Markdown, vérifie le sha256, nettoie en-têtes et pieds de page |
| `chunk.py` | découpe par sections (150 à 800 tokens), fusionne les trop courts, chaîne les voisins |
| `enrich.py` | métadonnées par LLM (`models.econome`) conformes au data model ; cache réutilisé |
| `build.py` | un fichier Markdown par chunk, avec en-tête et ligne `Source : <url>` |
| `upload.py` | crée ou retrouve la base, envoie les chunks nouveaux ou modifiés, attend l'indexation |
| `check.py` | vérifie ce qui est indexé : chaque fichier présent, 1 fichier = 1 chunk, texte, tags et métadonnées identiques |
| `ingest.py` | enchaîne les six étapes ci-dessus (simulation par défaut) |
| `search.py` | pose une question à la base : modes simple, rewrite, filtres, hyde, multi, rerank |
| `eval.py` | mesure rappel, refus hors corpus et faux refus par mode sur le jeu de questions |

Résultat de l'évaluation : mode simple 100 % de rappel mais 0 % de refus hors corpus ; mode rerank
96 % de rappel, 100 % de refus hors corpus, 1 faux refus.

## Déployer et tester

```bash
pip install -e ".[rag]"
python ucs/uc1-demarches/pipeline/ingest.py               # simulation
python ucs/uc1-demarches/pipeline/ingest.py --envoyer     # crée la base et envoie les chunks
python ucs/uc1-demarches/pipeline/search.py "Comment refaire ma carte d'identité ?" --mode rerank
python ucs/uc1-demarches/pipeline/eval.py                 # évaluation de la recherche
python scripts/deploy.py --uc uc1-demarches               # agent relié à la base (après l'ingestion)
pytest tests/unit/test_uc1_rag.py tests/e2e/test_uc1_demarches.py
```
