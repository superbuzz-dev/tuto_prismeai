"""M8 — Rapport de santé des dernières 24 h : appels, erreurs, taux d'erreur, durée moyenne.

    python M8/sante.py                 # 24 h, seuil 5 %
    python M8/sante.py --heures 2 --seuil 10

Deux sources, regroupées dans un seul tableau :
- automatisations : events du workspace (API events) — runtime.automations.executed (durée)
  et les events d'erreur (type « error » ou « *.failed »), rattachés à leur automatisation ;
- agents : l'activité Agent Factory (SDK, client.activity).
Code retour 1 si le taux d'erreur global dépasse le seuil : utilisable en cron ou en CI.
"""
import argparse
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import client, rest, workspace_id  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--heures", type=int, default=24)
p.add_argument("--seuil", type=float, default=5.0, help="taux d'erreur maximal en %%")
args = p.parse_args()
depuis = datetime.now(timezone.utc) - timedelta(hours=args.heures)

stats = defaultdict(lambda: {"appels": 0, "erreurs": 0, "durees": []})


# ---------- Automatisations : API events ----------

def events():
    http, page = rest(), 1
    while True:
        r = http.get(f"/workspaces/{workspace_id()}/events",
                     params={"afterDate": depuis.isoformat(), "limit": 500, "page": page})
        r.raise_for_status()
        lot = (r.json().get("result") or {}).get("events", []) if isinstance(r.json(), dict) else r.json()
        yield from lot
        if len(lot) < 500:
            return
        page += 1


for e in events():
    type_ = e.get("type", "")
    source = e.get("source") or {}
    payload = e.get("payload") or {}
    if type_ == "runtime.automations.executed":
        s = stats[f"automatisation {payload.get('slug') or source.get('automationSlug')}"]
        s["appels"] += 1
        if payload.get("duration") is not None:
            s["durees"].append(payload["duration"])
    elif type_ == "error" or type_.endswith(".failed"):
        stats[f"automatisation {source.get('automationSlug', '?')}"]["erreurs"] += 1


# ---------- Agents : activité Agent Factory ----------

def instant(a: dict):
    v = a.get("created_at") or a.get("createdAt") or a.get("timestamp")
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None


try:
    for a in client().activity.list(limit=100):
        t = instant(a)
        if t and t < depuis:
            break               # activité triée de la plus récente à la plus ancienne
        nom = a.get("agent_name") or a.get("agentName") or a.get("agent_id") or "?"
        s = stats[f"agent {nom}"]
        s["appels"] += 1
        if str(a.get("status", "")).lower() in ("failed", "error", "erreur"):
            s["erreurs"] += 1
        if a.get("duration_ms") is not None:
            s["durees"].append(a["duration_ms"])
except Exception as e:  # noqa: BLE001 — l'activité agents est un plus, pas un prérequis
    print(f"(activité des agents indisponible : {e})")


# ---------- Rapport ----------

print(f"Santé depuis {depuis:%d/%m %H:%M} UTC\n")
print(f"{'Objet':45} {'appels':>7} {'erreurs':>8} {'taux':>7} {'durée moy.':>11}")
total_appels = total_erreurs = 0
for nom, s in sorted(stats.items()):
    appels = max(s["appels"], s["erreurs"])
    taux = 100 * s["erreurs"] / appels if appels else 0
    duree = f"{sum(s['durees']) / len(s['durees']):.0f} ms" if s["durees"] else "—"
    print(f"{nom[:45]:45} {appels:>7} {s['erreurs']:>8} {taux:>6.1f}% {duree:>11}")
    total_appels += appels
    total_erreurs += s["erreurs"]

taux = 100 * total_erreurs / total_appels if total_appels else 0
print(f"\nTotal : {total_appels} appels, {total_erreurs} erreurs, taux {taux:.1f} % (seuil {args.seuil} %)")
sys.exit(1 if taux > args.seuil else 0)
