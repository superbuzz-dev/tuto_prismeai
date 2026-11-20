"""Déploiement déclaratif d'un agent : ucs/<uc>/agent/agent.yml + AGENT.md → Agent Factory.

agent.yml = champs de l'agent (name, description, profile, model, guardrails…) envoyés tels quels,
plus des sections propres au tuto, retirées avant l'envoi et traduites en outils :

    publish: true                 publier après création / mise à jour
    knowledge_bases: [...]        un outil file_search par base, désignée par sa clé (id lu dans `kbs`)
    functions: [...]              un outil function par webhook (url, parameters = JSON Schema,
                                  headers optionnels : ex. x-api-key: "{{ secrets.webhookApiKey }}")
    mcp_servers: [...]            un outil mcp par serveur (name, description, server, headers…) ;
                                  ses outils enfants s'appellent <name>__<outil> (ex. historique__data_delete)
    memoire: {...}                réglage de l'outil système memory : travail, session, long_terme (bool)
    sub_agents: [uc1-demarches]   orchestrateur : sous-agents désignés par leur UC (id lu dans `deployed`)

Identité : l'agent est retrouvé par l'id enregistré dans `deployed` (config du workspace,
deployedAgents), ses bases par celui de `kbs` (knowledgeBases), JAMAIS par leur nom :
un agent ou une base homonyme créés à la main ou par un ancien tuto ne sont pas touchés.

Outils : réconciliation complète. Les outils de l'agent sont ceux de agent.yml, et seulement eux
(un outil ajouté à la main dans la console est supprimé au déploiement suivant : le code fait foi).
"""
import copy
import re
import unicodedata
from pathlib import Path

import yaml
from prismeai import PrismeAI
from prismeai._exceptions import NotFoundError

from .templating import render

SECTIONS_TUTO = ("publish", "knowledge_bases", "functions", "mcp_servers", "sub_agents", "access", "memoire")
TYPES_GERES = {"file_search", "function", "mcp"}   # types d'outils pilotés par agent.yml


def tool_name(name: str) -> str:
    """« Marseille - Démarches » -> « marseille_demarches » (format exigé : ^[a-zA-Z0-9_-]+$)."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", ascii_name.lower()).strip("_")


def load(agent_dir: Path, ctx: dict) -> dict:
    """Lit et rend agent.yml ({{ ... }} remplacés), ajoute AGENT.md comme instructions."""
    d = render(yaml.safe_load((agent_dir / "agent.yml").read_text(encoding="utf-8")), ctx)
    d["instructions"] = (agent_dir / "AGENT.md").read_text(encoding="utf-8")
    return d


def _desired_tools(d: dict, kbs: dict) -> list[dict]:
    tools = []
    for kb in d.get("knowledge_bases", []):
        if kb["base"] not in kbs:
            raise RuntimeError(f"Base « {kb['base']} » pas encore créée (lancer l'ingestion RAG de l'UC d'abord)")
        tools.append(dict(type="file_search", name=kb["tool_name"], description=kb["description"],
                          vector_store_id=kbs[kb["base"]], max_num_results=kb.get("max_num_results", 5)))
    for fn in d.get("functions", []):
        tool = dict(type="function", name=fn["name"], description=fn["description"],
                    url=fn["url"], parameters=fn["parameters"])
        if fn.get("headers"):
            tool["headers"] = fn["headers"]
        tools.append(tool)
    for srv in d.get("mcp_servers", []):
        tools.append(dict(type="mcp", **srv))
    return tools


def _regler_memoire(client: PrismeAI, agent: dict, voulu: dict, log=print) -> dict:
    """Règle l'outil système memory (ajouté d'office, sans id) en réécrivant les outils système de l'agent.

    Par défaut, la plateforme active la mémoire long terme sur agent_full : souvenirs conservés
    d'une conversation à l'autre. Pour un agent grand public, on la coupe (données personnelles).
    """
    systeme = copy.deepcopy([t for t in agent.get("tools") or [] if t.get("type") == "system"])
    memoire = next((t for t in systeme if t.get("name") == "memory"), None)
    if memoire is None:
        log("  mémoire : ✗ outil memory absent (profil sans mémoire ?)")
        return agent
    params = memoire.setdefault("parameters", {})
    params["session_memory"] = bool(voulu.get("session", params.get("session_memory")))
    for type_ in params.get("types", []):
        cle = {"working_memory": "travail", "long_term": "long_terme"}.get(type_.get("id"))
        if cle in voulu:
            type_["enabled"] = bool(voulu[cle])
    agent = client.agents.update(agent["id"], tools=systeme)   # outils function/mcp recréés ensuite
    lu = next((t for t in agent.get("tools") or [] if t.get("name") == "memory"), {}).get("parameters", {})
    etat = {"travail": None, "long_terme": None}
    for type_ in lu.get("types", []):
        cle = {"working_memory": "travail", "long_term": "long_terme"}.get(type_.get("id"))
        if cle:
            etat[cle] = type_.get("enabled")
    etat["session"] = lu.get("session_memory")
    ok = all(etat.get(k) == bool(v) for k, v in voulu.items())
    log(f"  mémoire {etat} : {'✓' if ok else '✗ NON prise en compte'}")
    return agent


def _sub_agents(client: PrismeAI, ucs: list[str], deployed: dict) -> list[dict]:
    subs = []
    for uc in ucs:
        if uc not in deployed:
            raise RuntimeError(f"Sous-agent {uc} pas encore déployé (le déployer avant l'orchestrateur)")
        a = client.agents.get(deployed[uc])
        subs.append({"agent_id": a["id"], "name": tool_name(a["name"]), "description": a.get("description")})
    return subs


def deploy(client: PrismeAI, d: dict, agent_id: str | None, deployed: dict, kbs: dict | None = None,
           dry_run=False, log=print, on_created=None) -> str | None:
    """Crée ou met à jour l'agent, réconcilie ses outils, publie si demandé. Renvoie son id.

    on_created(id) est appelé juste après une création, pour enregistrer l'id avant toute autre étape.
    """
    payload = {k: v for k, v in d.items() if k not in SECTIONS_TUTO}
    if "sub_agents" in d:
        payload["sub_agents"] = _sub_agents(client, d["sub_agents"], deployed)

    voulus = _desired_tools(d, kbs or {})     # avant toute écriture : une base manquante arrête tout

    existant = None
    if agent_id:
        try:
            existant = client.agents.get(agent_id)
        except NotFoundError:
            log(f"  agent {agent_id} introuvable (supprimé ?) : il sera recréé")
    verbe = "mis à jour" if existant else "créé"
    if dry_run:
        log(f"  (simulation) agent {verbe} : {d['name']}, outils : {[t['name'] for t in voulus] or 'aucun'}")
        return agent_id
    agent = client.agents.update(existant["id"], **payload) if existant else client.agents.create(**payload)
    log(f"  agent {verbe} : {d['name']} ({agent['id']})")

    if not existant:
        if on_created:
            on_created(agent["id"])      # id enregistré AVANT la suite : une erreur ne crée pas de doublon
        # create ignore guardrails et tool_permissions (vérifié sur Alten) : on les repasse en update
        agent = client.agents.update(agent["id"], **payload)

    if "memoire" in d:
        agent = _regler_memoire(client, agent, d["memoire"], log)

    # Outils gérés par agent.yml : on supprime ceux en place, puis on (re)crée la cible.
    # Les outils « system » ajoutés par la plateforme (memory…) ne sont pas touchés.
    for old in list(client.tools.list(agent["id"])):   # liste figée avant de supprimer
        if old.get("type") in TYPES_GERES and old.get("id"):
            client.tools.delete(agent["id"], old["id"])
    for t in voulus:
        client.tools.create(agent["id"], **t)
        log(f"  outil {t['type']} : {t['name']}")

    # Permissions d'outils (HITL) : relues sur le brouillon, comme les garde-fous
    for regle in (d.get("tool_permissions") or {}).get("tools", []):
        lues = {(r.get("tool"), r.get("policy")) for r in ((agent.get("tool_permissions") or {}).get("tools") or [])}
        ok = (regle["tool"], regle["policy"]) in lues
        log(f"  permission {regle['tool']} = {regle['policy']} : {'✓ active' if ok else '✗ NON prise en compte'}")

    # Garde-fous : vérifiés sur la réponse de create / update (= le brouillon).
    # agents.get renvoie la version PUBLIÉE : avant publish, elle n'a pas encore nos changements.
    actifs = {g.get("id") for g in (agent.get("guardrails") or [])}
    for g in d.get("guardrails", []):
        log(f"  garde-fou {g['id']} : {'✓ actif' if g['id'] in actifs else '✗ NON pris en compte'}")

    if d.get("publish"):
        client.agents.publish(agent["id"])
        log("  publié")
        # publish remet la visibilité à « public » (vérifié sur Alten) : on réapplique celle voulue
        if d.get("visibility", "public") != "public":
            agent = client.agents.update(agent["id"], visibility=d["visibility"])
            ok = agent.get("visibility") == d["visibility"]
            log(f"  visibilité {d['visibility']} : {'✓' if ok else '✗ NON prise en compte'}")
    return agent["id"]
