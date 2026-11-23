"""M7 — Pousser l'automatisation (webhook) « demander » dans le workspace et choisir l'agent qu'elle appelle.

    python M7/deployer.py                                # agent « Démarches usagers » (RAG M3)
    python M7/deployer.py --agent "Équipements municipaux"   # même appelant, autre source (Collections M5)

1. config.agentId = id de l'agent choisi (PATCH /config REMPLACE toute la valeur : on relit, fusionne, réécrit) ;
2. automatisations/demander.yml créée ou mise à jour (son slug = le nom du fichier) ;
3. affiche l'URL du webhook, à mettre dans page.html, requetes.http ou appeler.py.
"""
import argparse
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import agent_par_nom, client, rest, workspace_id  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--agent", default="Démarches usagers", help="nom affiché de l'agent appelé (publié)")
args = p.parse_args()

agent = agent_par_nom(client(), args.agent) or sys.exit(f"Agent « {args.agent} » introuvable")
ws = workspace_id()
http = rest()


def ok(r):
    if r.is_error:
        sys.exit(f"{r.request.method} {r.request.url.path} → {r.status_code} : {r.text[:300]}")
    return r.json() if r.content else None


config = (ok(http.get(f"/workspaces/{ws}/config")) or {}).get("value") or {}
ok(http.patch(f"/workspaces/{ws}/config", json={"value": {**config, "agentId": agent["id"]}}))
print(f"config.agentId = {agent['id']} ({args.agent})")

auto = yaml.safe_load((Path(__file__).resolve().parent / "automatisation" / "demander.yml").read_text(encoding="utf-8"))
existe = http.get(f"/workspaces/{ws}/automations/{auto['slug']}").status_code == 200
ok(http.patch(f"/workspaces/{ws}/automations/{auto['slug']}", json=auto) if existe
   else http.post(f"/workspaces/{ws}/automations", json=auto))
print(f"Automatisation {auto['slug']} {'mise à jour' if existe else 'créée'}")
print(f"\nURL : {http.base_url}/workspaces/{ws}/webhooks/{auto['slug']}")
