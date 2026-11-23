"""Ménage de la plateforme avant de repartir de zéro (plan v3).

    python menage.py                # INVENTAIRE seul : rien n'est supprimé
    python menage.py --supprimer    # supprime, après confirmation explicite (taper « oui »)

Candidats à la suppression : tout ce que le compte possède dans Agent Factory (agents), Knowledges
(bases) et Collections v3, plus les workspaces des anciennes versions (WORKSPACES_ANCIENS).
Jamais touché : le workspace « Formation Prisme.ai » et tout workspace qui n'est pas listé ci-dessous.
"""
import argparse
import sys

from commun import client, rest

WORKSPACES_ANCIENS = {"Marseille - Services", "demo-bonjour", "Marseille - Services (UC)"}
COLLECTIONS = "/workspaces/slug:ai-collection-v3/webhooks/v1/collections"

p = argparse.ArgumentParser()
p.add_argument("--supprimer", action="store_true")
args = p.parse_args()

c, http = client(), rest()
candidats = []   # (type, id, nom, fonction de suppression)

for a in c.agents.list():
    candidats.append(("agent", a["id"], a["name"], lambda i=a["id"]: c.agents.delete(i)))
for b in c.knowledge_bases.list(limit=100):
    candidats.append(("base", b["id"], b["name"], lambda i=b["id"]: c.knowledge_bases.delete(i)))

r = http.get(COLLECTIONS, params={"limit": 100})
if r.is_success:
    corps = r.json()
    for col in (corps.get("collections") or corps.get("data") or []) if isinstance(corps, dict) else corps:
        cid = col.get("collection_id") or col.get("id")
        candidats.append(("collection", cid, col.get("name"),
                          lambda i=cid: http.delete(f"{COLLECTIONS}/{i}").raise_for_status()))
else:
    print(f"(collections non listées : {r.status_code})")

r = http.get("/workspaces", params={"limit": 200})
r.raise_for_status()
for w in r.json():
    if w["name"] in WORKSPACES_ANCIENS:
        candidats.append(("workspace", w["id"], w["name"],
                          lambda i=w["id"]: http.delete(f"/workspaces/{i}").raise_for_status()))
    else:
        print(f"conservé : workspace {w['id']} {w['name']}")

print(f"\n{len(candidats)} objet(s) à supprimer :")
for type_, id_, nom, _ in candidats:
    print(f"  {type_:10} {id_:45} {nom}")

if not args.supprimer:
    sys.exit("\nInventaire seul. Relancer avec --supprimer pour supprimer.")
if input(f"\nSupprimer ces {len(candidats)} objets ? (oui/non) ").strip().lower() != "oui":
    sys.exit("Rien n'a été supprimé.")
for type_, id_, nom, supprimer in candidats:
    try:
        supprimer()
        print(f"  ✓ {type_} {nom}")
    except Exception as e:  # noqa: BLE001 — on continue, et on dit ce qui reste
        print(f"  ✗ {type_} {nom} : {e}")
