"""Petits utilitaires partagés par les scripts des modules M3 → M10.

M0, M1 et M2 n'en dépendent pas : ils montrent le SDK « à nu ». Ensuite, on factorise ici
ce qui se répète d'un module à l'autre, et rien de plus :

    from commun import client, rest, agent_par_nom, deployer_agent, demander

- client()           SDK officiel (agents, bases Knowledges, fichiers…)
- rest()             httpx pour ce que le SDK ne couvre pas (workspaces, automatisations, events, Collections)
- agent_par_nom()    retrouver un agent par son nom affiché
- deployer_agent()   dossier agent/ (agent.yml + AGENT.md) → agent créé ou mis à jour, outils, publication
- demander()         envoyer un message à un agent, renvoyer (texte, contextId, usage)
"""
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv
from prismeai import PrismeAI

RACINE = Path(__file__).resolve().parent
load_dotenv(RACINE / ".env")


# ---------- Connexion ----------

def env(nom: str, obligatoire: bool = True) -> str:
    valeur = os.environ.get(nom, "").strip()
    if obligatoire and not valeur:
        sys.exit(f"Variable {nom} absente du fichier .env (voir .env.example)")
    return valeur


def api_url() -> str:
    return env("PRISMEAI_API_URL").rstrip("/")


def client() -> PrismeAI:
    return PrismeAI(bearer_token=env("PRISMEAI_ACCESS_TOKEN"), base_url=api_url())


def rest(timeout: float = 60) -> httpx.Client:
    """Client httpx déjà authentifié ; base_url = l'API (…/v2). Penser à r.raise_for_status()."""
    return httpx.Client(base_url=api_url(), timeout=timeout,
                        headers={"Authorization": f"Bearer {env('PRISMEAI_ACCESS_TOKEN')}"})


def workspace_id() -> str:
    return env("WORKSPACE_ID")


# ---------- Agents ----------

def nom_outil(nom: str) -> str:
    """« Frais - Contrôleur » → « frais_controleur » (format exigé : ^[a-zA-Z0-9_-]+$)."""
    ascii_ = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", ascii_.lower()).strip("_")


def agent_par_nom(c: PrismeAI, nom: str) -> dict | None:
    return next((a for a in c.agents.list() if a.get("name") == nom), None)


def base_par_nom(c: PrismeAI, nom: str) -> dict | None:
    return next((b for b in c.knowledge_bases.list(name=nom, limit=50) if b.get("name") == nom), None)


SECTIONS_LOCALES = ("publish", "knowledge_bases", "mcp_servers", "sub_agents", "access")


def lire_agent(dossier: Path) -> dict:
    """agent.yml + AGENT.md (le prompt) ; ${VAR} remplacé par la variable d'environnement VAR."""
    texte = (dossier / "agent.yml").read_text(encoding="utf-8")
    texte = re.sub(r"\$\{(\w+)\}", lambda m: os.environ.get(m.group(1), m.group(0)), texte)
    d = yaml.safe_load(texte)
    d["instructions"] = (dossier / "AGENT.md").read_text(encoding="utf-8")
    return d


def _outils(c: PrismeAI, d: dict) -> list[dict]:
    outils = []
    for kb in d.get("knowledge_bases", []):
        base = base_par_nom(c, kb["base"])
        if base is None:
            sys.exit(f"Base Knowledges « {kb['base']} » introuvable : la créer d'abord")
        outils.append(dict(type="file_search", name=kb["tool_name"], description=kb["description"],
                           vector_store_id=base["id"], max_num_results=kb.get("max_num_results", 5)))
    for srv in d.get("mcp_servers", []):
        outils.append(dict(type="mcp", **srv))
    return outils


def _sous_agents(c: PrismeAI, noms: list[str]) -> list[dict]:
    """Sous-agents désignés par leur nom affiché → {agent_id, name (nom d'outil), description}."""
    par_nom = {a["name"]: a for a in c.agents.list()}
    manquants = [n for n in noms if n not in par_nom]
    if manquants:
        sys.exit(f"Sous-agents introuvables (à créer d'abord) : {manquants}")
    return [{"agent_id": par_nom[n]["id"], "name": nom_outil(n), "description": par_nom[n].get("description")}
            for n in noms]


def deployer_agent(c: PrismeAI, dossier: Path) -> dict:
    """Crée ou met à jour l'agent décrit dans dossier/ (retrouvé par son nom), puis ses outils.

    Outils file_search et mcp : ceux de agent.yml remplacent ceux en place.
    Les outils « system » ajoutés par la plateforme (memory…) ne sont jamais touchés.
    """
    d = lire_agent(dossier)
    charge = {k: v for k, v in d.items() if k not in SECTIONS_LOCALES}
    if "sub_agents" in d:
        charge["sub_agents"] = _sous_agents(c, d["sub_agents"])
    outils = _outils(c, d)   # avant toute écriture : une base manquante arrête tout

    existant = agent_par_nom(c, d["name"])
    if existant:
        agent = c.agents.update(existant["id"], **charge)
        print(f"Agent mis à jour : {d['name']} ({agent['id']})")
    else:
        agent = c.agents.create(**charge)
        # create ignore guardrails et tool_permissions (constaté sur Alten) : on les repasse en update
        agent = c.agents.update(agent["id"], **charge)
        print(f"Agent créé : {d['name']} ({agent['id']})")

    for ancien in list(c.tools.list(agent["id"])):
        if ancien.get("type") in ("file_search", "mcp") and ancien.get("id"):
            c.tools.delete(agent["id"], ancien["id"])
    for o in outils:
        c.tools.create(agent["id"], **o)
        print(f"  outil {o['type']} : {o['name']}")

    # Garde-fous relus sur la réponse d'update (= le brouillon ; agents.get renvoie la version publiée)
    actifs = {g.get("id") for g in agent.get("guardrails") or []}
    for g in d.get("guardrails", []):
        print(f"  garde-fou {g['id']} : {'✓ actif' if g['id'] in actifs else '✗ NON pris en compte'}")

    if d.get("publish"):
        c.agents.publish(agent["id"])
        print("  publié")
    return agent


# ---------- Conversation ----------

def texte_reponse(reponse: dict) -> str:
    """Texte de l'agent : task.output.messages[role=agent].parts[].text"""
    task = reponse.get("task") or reponse
    out = task.get("output") or {}
    if isinstance(out, str):
        return out
    return "\n".join("".join(p.get("text", "") for p in m.get("parts") or [])
                     for m in out.get("messages", []) if m.get("role") == "agent").strip()


def demander(c: PrismeAI, agent_id: str, question: str, context_id: str | None = None,
             essais: int = 4) -> tuple[str, str | None, dict]:
    """Envoie une question ; renvoie (texte, contextId pour continuer le fil, usage en tokens).

    Le LLM Gateway répond 429 au-delà de 2-3 appels simultanés : on réessaie avec une pause croissante.
    """
    message = {"parts": [{"text": question}]}
    if context_id:
        message["contextId"] = context_id
    for i in range(essais):
        try:
            r = c.agents.messages.send(agent_id, message=message)
            break
        except Exception as e:  # noqa: BLE001 — RateLimitError et 5xx passagers
            if i == essais - 1 or ("429" not in str(e) and "Too many" not in str(e)):
                raise
            time.sleep(5 * (i + 1))
    task = r.get("task") or r
    return texte_reponse(r), task.get("contextId"), task.get("usage") or {}
