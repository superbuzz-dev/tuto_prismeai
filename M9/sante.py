"""M9 — Rapport de santé des dernières 24 h : appels, erreurs, taux d'erreur, durée, par automatisation et par agent.

    python M9/sante.py                 # seuil 5 %
    python M9/sante.py --seuil 10

Deux sources, regroupées dans un seul tableau :
- automatisations : l'API events du workspace (REST), events « runtime.automations.executed » ;
  une exécution est en erreur si son output porte une clé « erreur » (convention des automatisations de M8)
  ou si un event d'erreur (« error », « *.failed ») vient de cette automatisation ;
- agents de la formation (nom en MX_… ou Bonus_…) : client.analytics.get(agent_id, period="1d") (SDK) : appels au modèle, erreurs, durée médiane.
Code retour 1 si le taux d'erreur global dépasse le seuil : utilisable en cron ou en CI.
"""
import argparse
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import httpx
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

p = argparse.ArgumentParser()
p.add_argument("--seuil", type=float, default=5.0, help="taux d'erreur maximal en %%")
args = p.parse_args()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
http = httpx.Client(
    base_url=os.environ["PRISMEAI_API_URL"],
    headers={"Authorization": f"Bearer {os.environ['PRISMEAI_ACCESS_TOKEN']}"},
    timeout=60,
)
ws = os.environ["WORKSPACE_ID"]
depuis = datetime.now(timezone.utc) - timedelta(hours=24)
lignes = []          # (objet, appels, erreurs, durée en ms)

# ---------------------------------------------------------------- 1. Automatisations : API events
stats = defaultdict(lambda: {"appels": 0, "erreurs": 0, "durees": []})
page = 0                                            # attention : la 1re page est la page 0
while True:
    r = http.get(f"/workspaces/{ws}/events", params={"afterDate": depuis.isoformat(), "limit": 100, "page": page})
    r.raise_for_status()
    lot = r.json()["result"]["events"]
    for e in lot:
        if e["type"] == "runtime.automations.executed":
            s = stats[e["source"]["automationSlug"]]
            s["appels"] += 1
            s["durees"].append(e["aggPayload"]["duration"])
            sortie = e["payload"].get("output")        # un dict, ou sa version texte pour les gros events
            if (isinstance(sortie, dict) and "erreur" in sortie) or str(sortie).startswith("{'erreur'"):
                s["erreurs"] += 1
        elif (e["type"] == "error" or e["type"].endswith(".failed")) and e["source"].get("automationSlug"):
            stats[e["source"]["automationSlug"]]["erreurs"] += 1
    if len(lot) < 100:
        break
    page += 1

for slug, s in stats.items():
    lignes.append((f"automatisation {slug}", s["appels"], min(s["erreurs"], s["appels"]),
                   sum(s["durees"]) / len(s["durees"])))

# ---------------------------------------------------------------- 2. Agents : analytics Agent Factory
for agent in client.agents.list():
    if not re.match(r"(M\d+|Bonus)_", agent["name"]):     # les agents de la formation seulement
        continue
    resume = client.analytics.get(agent["id"], period="1d")["summary"]      # 1d = les dernières 24 h
    appels = resume["engagement"]["llm_calls"]
    if appels:
        perf = resume["performance"]
        lignes.append((f"agent {agent['name']}", appels, perf["error_count"], perf["p50_ms"]))

# ---------------------------------------------------------------- 3. Rapport
print(f"Santé depuis {depuis:%d/%m %H:%M} UTC (workspace {ws} et agents MX_…)\n")
print(f"{'Objet':55} {'appels':>7} {'erreurs':>8} {'taux':>7} {'durée':>9}")
for nom, appels, erreurs, duree in sorted(lignes):
    print(f"{nom[:55]:55} {appels:>7} {erreurs:>8} {100 * erreurs / appels:>6.1f}% {duree:>7.0f} ms")

total_appels = sum(l[1] for l in lignes)
total_erreurs = sum(l[2] for l in lignes)
taux = 100 * total_erreurs / total_appels if total_appels else 0
print(f"\nTotal : {total_appels} appels, {total_erreurs} erreurs, taux {taux:.1f} % (seuil {args.seuil} %)")
print("Durée : moyenne des exécutions pour une automatisation, médiane (p50) pour un agent.")
sys.exit(1 if taux > args.seuil else 0)
