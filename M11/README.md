# M11 — Use case : analyse financière comparative (hors plan)

Page Streamlit → automatisation (webhook) → agent d'analyse financière → analyse affichée dans la page.

```
app.py (Streamlit)                       Prisme.ai
  2 fichiers déposés ─ texte extrait ─►  webhook M11_comparer_code ─► agent M11_Analyste financier_code
  analyse en Markdown ◄──────────────── {"analyse", "conversation"} ◄─┘
```

## Code

| Fichier | Rôle |
|---|---|
| `instructions.md` | le prompt de l'agent : synthèse, tableau d'indicateurs, points d'attention, recommandations |
| `creer_agent.py` | crée (ou met à jour) et publie l'agent `M11_Analyste financier_code` (Haiku, sans outil) |
| `automatisation/comparer.yml` | le webhook en DSUL : `{document_1: {nom, texte}, document_2: {…}}` → agent → `{analyse, conversation}` ; 400 si un texte manque, 502 si l'agent échoue |
| `creer_webhook.py` | clé API de l'agent → secret du workspace, puis pousse l'automatisation (même principe qu'en M8) |
| `app.py` | la page : deux dépôts de fichiers (PDF, md, txt, csv), bouton « Comparer », affichage du résultat |
| `documents/` | deux rapports annuels d'exemple (société fictive, 2024 et 2025) |

```bash
pip install -e .                 # ajoute streamlit et pypdf
python M11/creer_agent.py
python M11/creer_webhook.py
streamlit run M11/app.py         # puis déposer les deux fichiers de M11/documents/
```

## Pièges (constatés sur l'instance Alten, 2026-11-26)

1. **L'appel est coupé à 30 s** (504 Gateway Time-out), webhook comme SDK (`messages.send`, et même `messages.stream`,
   qui arrive d'un bloc) ; `configuration: {blocking: false}` est ignoré. Avec Sonnet et une analyse longue, on dépasse.
   D'où Haiku et une réponse limitée à 400 mots : ~14 s sur les documents d'exemple. Des documents très longs
   peuvent encore dépasser.
2. **PDF scannés** : `pypdf` ne lit que le texte présent dans le PDF ; une image scannée donne un texte vide (la page le signale).
3. Le webhook est public, comme en M8 : quiconque a l'URL peut faire analyser des documents.
4. Si `~/.streamlit/config.toml` impose un certificat SSL : `streamlit run M11/app.py --server.sslCertFile "" --server.sslKeyFile ""`.
