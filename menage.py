"""Ménage de la plateforme : les objets créés par la formation, repérés par leur nom (MX_… ou Bonus_…).

    python menage.py                                  # INVENTAIRE seul : rien n'est supprimé
    python menage.py --module M3                      # un seul module (Bonus pour bonus_app_web/)
    python menage.py --module M6 --variante yml       # … et une seule variante (code ou yml)
    python menage.py --supprimer                      # supprime, après confirmation (taper « oui »)

Objets visés, créés par les scripts (nom en MX_…_code ou MX_…_yml) : agents et bases Knowledges (SDK), collections (Collections v3, REST), et dans le workspace
WORKSPACE_ID automatisations, pages, secrets et leurs entrées de config (REST).
Jamais touché : les objets créés dans la console (sans suffixe _code ou _yml), tout ce qui est hors
formation (dont la base prisme-docs, utilisée par M2), les workspaces eux-mêmes.
Relancer ensuite les scripts d'un module recrée ses objets.
"""
import argparse
import os
import re
import sys

import httpx
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

p = argparse.ArgumentParser()
p.add_argument("--module", help="M2 … M11, ou Bonus")
p.add_argument("--variante", choices=["code", "yml"])
p.add_argument("--supprimer", action="store_true")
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
COLLECTIONS = "/workspaces/slug:ai-collection-v3/webhooks/v1/collections"


def vise(nom: str) -> bool:
    """Objet créé par un script de la formation (MX_…_code ou MX_…_yml), qui passe --module et --variante."""
    if not re.match(r"(M\d+|Bonus)_.*_(code|yml)$", nom):
        return False                     # objets console (sans suffixe) et objets hors formation : jamais
    if args.module and not nom.startswith(f"{args.module}_"):
        return False
    return not args.variante or nom.endswith(f"_{args.variante}")


# ---------------------------------------------------------------- 1. Inventaire
candidats = []          # (type, nom, fonction de suppression) — dans l'ordre de suppression

contenu = http.get(f"/workspaces/{ws}").json()
for slug in contenu.get("automations") or {}:
    if vise(slug):
        candidats.append(("automatisation", slug, lambda s=slug: http.delete(f"/workspaces/{ws}/automations/{s}")))
for slug in contenu.get("pages") or {}:
    if vise(slug):
        candidats.append(("page", slug, lambda s=slug: http.delete(f"/workspaces/{ws}/pages/{s}")))
for nom in http.get(f"/workspaces/{ws}/security/secrets").json():
    if vise(nom):
        candidats.append(("secret", nom, lambda n=nom: http.delete(f"/workspaces/{ws}/security/secrets/{n}")))

for agent in client.agents.list():
    if vise(agent["name"]):
        candidats.append(("agent", agent["name"], lambda i=agent["id"]: client.agents.delete(i)))
for col in http.get(COLLECTIONS, params={"limit": 100}).json()["items"]:
    if vise(col["name"]):
        candidats.append(("collection", col["name"], lambda i=col["coll_id"]: http.delete(f"{COLLECTIONS}/{i}")))
for base in client.knowledge_bases.list():
    if vise(base["name"]):
        candidats.append(("base", base["name"], lambda i=base["id"]: client.knowledge_bases.delete(i)))

filtre = " ".join(f for f in (args.module, args.variante) if f) or "toute la formation"
print(f"{len(candidats)} objet(s) visé(s) ({filtre}) :")
for type_, nom, _ in candidats:
    print(f"  {type_:15} {nom}")

if not candidats:
    sys.exit(0)
if not args.supprimer:
    sys.exit("\nInventaire seul. Relancer avec --supprimer pour supprimer.")
if input(f"\nSupprimer définitivement ces {len(candidats)} objets ? (oui/non) ").strip().lower() != "oui":
    sys.exit("Rien n'a été supprimé.")

# ---------------------------------------------------------------- 2. Suppression
for type_, nom, supprimer in candidats:
    try:
        r = supprimer()
        if isinstance(r, httpx.Response):
            r.raise_for_status()
        print(f"  supprimé : {type_} {nom}")
    except Exception as e:          # on continue, et on dit ce qui reste
        print(f"  ÉCHEC    : {type_} {nom} : {e}")

# Les entrées de config qui pointaient vers un secret supprimé (PATCH /config remplace tout : relire, réécrire)
config = http.get(f"/workspaces/{ws}/config").json().get("value") or {}
restes = {cle: valeur for cle, valeur in config.items() if not vise(cle)}
if restes != config:
    http.patch(f"/workspaces/{ws}/config", json={"value": restes}).raise_for_status()
    print(f"  config : {len(config) - len(restes)} entrée(s) retirée(s)")
