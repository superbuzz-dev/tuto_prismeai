"""M11 — Page Streamlit : déposer deux documents financiers, obtenir l'analyse comparative de l'agent.

    streamlit run M11/app.py

La page lit le texte des fichiers (PDF, Markdown, texte) et l'envoie au webhook « M11_comparer_code ».
Elle ne connaît que l'URL du webhook : ni jeton, ni agent.
"""
import io
import os

import httpx
import streamlit as st
from dotenv import load_dotenv
from pypdf import PdfReader

load_dotenv()
url = f"{os.environ['PRISMEAI_API_URL'].rstrip('/')}/workspaces/{os.environ['WORKSPACE_ID']}/webhooks/M11_comparer_code"


def lire(fichier):
    """Le texte du fichier déposé : pages d'un PDF, ou contenu d'un fichier texte."""
    if fichier.name.lower().endswith(".pdf"):
        return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(fichier.getvalue())).pages)
    return fichier.getvalue().decode("utf-8", errors="replace")


st.title("Analyse financière comparative")

colonne_1, colonne_2 = st.columns(2)
fichier_1 = colonne_1.file_uploader("Document 1", type=["pdf", "md", "txt", "csv"])
fichier_2 = colonne_2.file_uploader("Document 2", type=["pdf", "md", "txt", "csv"])

if st.button("Comparer", type="primary", disabled=not (fichier_1 and fichier_2)):
    corps = {
        "document_1": {"nom": fichier_1.name, "texte": lire(fichier_1)},
        "document_2": {"nom": fichier_2.name, "texte": lire(fichier_2)},
    }
    if not corps["document_1"]["texte"].strip() or not corps["document_2"]["texte"].strip():
        st.error("Aucun texte lu dans l'un des fichiers (PDF scanné ?).")
        st.stop()

    with st.spinner("L'agent analyse les deux documents…"):
        try:
            r = httpx.post(url, json=corps, timeout=300)
            data = r.json()
        except (httpx.HTTPError, ValueError) as e:
            st.error(f"Appel du webhook impossible : {e}")
            st.stop()

    if r.is_error or not data.get("analyse"):
        st.error(f"Échec ({r.status_code}) : {data}")
    else:
        st.markdown(data["analyse"])
        st.caption(f"Conversation {data['conversation']}")
