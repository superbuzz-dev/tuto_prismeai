"""UC1 — cohérence du RAG sans appel réseau : registre des sources, réglages, jeu d'évaluation."""
import hashlib
import json
import re

import yaml

from prismeai_tuto.settings import ROOT

UC1 = ROOT / "ucs" / "uc1-demarches"
RAG = UC1 / "rag"
NOM = re.compile(r"^[a-z0-9_]+__[a-z0-9-]+__v[\w.]+__\d{4}-\d{2}-\d{2}$")


def _yaml(p):
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def test_chaque_document_est_trace_dans_sources_yml():
    sources = {d["fichier"]: d for d in _yaml(RAG / "sources.yml")["documents"] if not d.get("retire")}
    fichiers = {p.name: p for p in (RAG / "raw").iterdir() if p.is_file()}
    assert set(fichiers) == set(sources), "raw/ et sources.yml doivent lister les mêmes fichiers"
    for nom, p in fichiers.items():
        src = sources[nom]
        assert NOM.match(p.stem), f"{nom} : nom non conforme <doc_type>__<sujet>__v<version>__<date>"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == src["sha256"], f"{nom} : sha256 périmé"
        assert src.get("url") or src.get("publie_sur"), f"{nom} : ni url ni publie_sur"
        for u in (src.get("url"), src.get("publie_sur")):
            assert u is None or u.startswith("https://"), f"{nom} : URL non https"


def test_doc_types_du_corpus_existent_dans_le_data_model():
    dm = _yaml(RAG / "data_model.yml")
    types = {k for fam in dm["doc_type"]["familles"].values() for k in fam}
    for p in (RAG / "raw").iterdir():
        assert p.name.split("__")[0] in types, f"{p.name} : doc_type absent de data_model.yml"


def test_agent_branche_sur_la_base_de_l_uc():
    rag = _yaml(RAG / "rag.yml")
    agent = _yaml(UC1 / "agent" / "agent.yml")
    bases = [kb["base"] for kb in agent["knowledge_bases"]]
    assert bases == [rag["base"]["cle"]]
    assert agent["knowledge_bases"][0]["max_num_results"] == rag["recherche"]["k_final"]
    assert rag["base"]["taille_chunk"] > rag["chunk"]["max_tokens"], "la plateforme recouperait nos chunks"


def test_agent_grand_public_sans_outil_d_ecriture():
    agent = _yaml(UC1 / "agent" / "agent.yml")
    assert not agent.get("functions") and not agent.get("mcp_servers"), "UC1 informe, il n'agit pas"
    ids = {g["id"] for g in agent["guardrails"]}
    assert {"injection-detect", "pii-detect", "topic-guard", "hallucination-check"} <= ids


def test_jeu_d_evaluation_bien_forme():
    lignes = (RAG / "eval" / "questions.jsonl").read_text(encoding="utf-8").splitlines()
    docs = {p.stem for p in (RAG / "raw").iterdir()}
    hors_corpus = 0
    for ligne in lignes:
        q = json.loads(ligne)
        assert q["question"].strip() and q["categorie"]
        hors_corpus += not q["attendu"]
        for cid in q["attendu"]:
            doc, _, pos = cid.rpartition("-")
            assert doc in docs and pos.isdigit(), f"chunk attendu inconnu : {cid}"
    assert hors_corpus >= 3, "il faut des questions hors corpus pour mesurer le refus"
