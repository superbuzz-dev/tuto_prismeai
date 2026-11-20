"""Ce que partagent les étapes du pipeline RAG de l'UC1 : chemins, réglages, data model, plateforme.

Les étapes hors ligne (convert, chunk, build) n'utilisent que les chemins et le data model ;
la connexion (.env) n'est chargée qu'à la première demande (enrich, upload, check, search, eval).
"""
import functools
import json
import sys
import time
from pathlib import Path

import httpx
import yaml

UC_DIR = Path(__file__).resolve().parent.parent
RAG = UC_DIR / "rag"
ROOT = UC_DIR.parent.parent
sys.path.insert(0, str(ROOT))

from prismeai._exceptions import RateLimitError  # noqa: E402

from prismeai_tuto import workspace  # noqa: E402
from prismeai_tuto.client import Rest, sdk  # noqa: E402
from prismeai_tuto.settings import load  # noqa: E402

conf = yaml.safe_load((RAG / "rag.yml").read_text(encoding="utf-8"))
DM = yaml.safe_load((RAG / "data_model.yml").read_text(encoding="utf-8"))
SOURCES = {d["fichier"]: d for d in yaml.safe_load((RAG / "sources.yml").read_text(encoding="utf-8"))["documents"]
           if not d.get("retire")}

# doc_type autorisés : {clé: définition}, toutes familles confondues
TYPES = {k: v or {} for fam in DM["doc_type"]["familles"].values() for k, v in fam.items()}

# identifiants recopiés en tags : ils reviennent avec chaque résultat de recherche
IDS_EN_TAGS = ["chunk_id", "doc_id", "prev_chunk_id", "next_chunk_id", "doc_version", "date_effet"]


def chemin(cle: str) -> Path:
    """Dossier ou fichier de rag.yml → chemin absolu."""
    return RAG / conf["dossiers"][cle]


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT))


def a_plat(v) -> str:
    """Tags et metadata de la plateforme = texte : une liste devient « a | b | c », None devient vide."""
    if v is None:
        return ""
    return " | ".join(map(str, v)) if isinstance(v, list) else str(v)


# ---------- Plateforme (chargée à la demande) ----------

@functools.cache
def settings():
    return load()


@functools.cache
def client():
    return sdk(settings())


@functools.cache
def rest():
    return Rest(settings(), timeout=60)


@functools.cache
def ws_id() -> str:
    nom = settings().conf["workspace"]["name"]
    ws = workspace.find(rest(), nom)
    if ws is None:
        sys.exit(f"Workspace « {nom} » absent : lancer d'abord scripts/deploy.py")
    return ws["id"]


def base_id() -> str | None:
    """Id de la base, lu dans la config du workspace (knowledgeBases.<cle>) ; None si pas encore créée."""
    return (workspace.get_config(rest(), ws_id()).get("knowledgeBases") or {}).get(conf["base"]["cle"])


def enregistrer_base(kb_id: str) -> None:
    workspace.merge_config(rest(), ws_id(), {"knowledgeBases": {conf["base"]["cle"]: kb_id}})


def avec_patience(appel, *a, **kw):
    """« Too many requests » → on attend de plus en plus longtemps, puis on réessaie."""
    for attente in (2, 5, 15, 30, 60):
        try:
            return appel(*a, **kw)
        except RateLimitError:
            print(f"  … limite de débit, pause {attente} s", flush=True)
            time.sleep(attente)
    return appel(*a, **kw)


# ---------- LLM Gateway : sortie structurée par appel d'outil forcé ----------
# Le LLM Gateway ignore `response_format: json_schema` avec Claude : on impose un appel d'outil
# (`tools` + `tool_choice`) dont les paramètres sont le schéma attendu.

def modele(role: str) -> str:
    """rag.yml → llm.<role> = clé de config/<env>.yml (models) → nom du modèle."""
    return settings().conf["models"][conf["llm"][role]]


def appeler_llm(role: str, systeme: str, utilisateur: str, schema: dict, essais: int = 3) -> dict:
    s = settings()
    corps = {
        "model": modele(role), "temperature": 0,
        "messages": [{"role": "system", "content": systeme}, {"role": "user", "content": utilisateur}],
        "tools": [{"type": "function", "function": {"name": "repondre", "description": "Réponse structurée",
                                                     "parameters": schema}}],
        "tool_choice": {"type": "function", "function": {"name": "repondre"}},
    }
    url = s.api_url + "/workspaces/slug:llm-gateway/webhooks/v1/chat/completions"
    erreur = None
    for _ in range(essais):
        try:
            r = httpx.post(url, headers={"Authorization": f"Bearer {s.token}"}, json=corps, timeout=120)
            for attente in (5, 15, 30, 60):    # 429 « Too Many Requests » : pause croissante
                if r.status_code != 429:
                    break
                time.sleep(attente)
                r = httpx.post(url, headers={"Authorization": f"Bearer {s.token}"}, json=corps, timeout=120)
            r.raise_for_status()
            appel = r.json()["choices"][0]["message"]["tool_calls"][0]
            return json.loads(appel["function"]["arguments"])
        except Exception as e:   # réseau, quota, réponse sans appel d'outil…
            erreur = e
    raise RuntimeError(f"LLM Gateway : échec après {essais} essais ({erreur})")
