"""UC3 (M15) : prioriser des signalements depuis Python, via une automation qui exécute du Custom Code.

    python ucs/uc3-backoffice/prioriser.py                          # file ouverte, 50 plus prioritaires
    python ucs/uc3-backoffice/prioriser.py --type voirie --arrondissement 6
    python ucs/uc3-backoffice/prioriser.py SIG-20261120-3FA9C2 …     # numéros précis

1. uc3-signalements-lister (webhook interne) donne la file si aucun numéro n'est passé ;
2. uc3-priorisation exécute la fonction Python prioriser_signalement (Custom Code) sur chaque numéro,
   écrit score, niveau et adresse normalisée dans la table, et renvoie son correlationId ;
3. ce correlationId retrouve toute l'exécution dans Activity (console) ou par l'API des événements.

Clé : SECRET_BACKOFFICE_API_KEY (.env), en-tête x-api-key — jamais la clé des webhooks publics.
"""
import argparse
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from prismeai_tuto import workspace  # noqa: E402
from prismeai_tuto.client import Rest  # noqa: E402
from prismeai_tuto.settings import load  # noqa: E402

LOT = 100          # maximum accepté par uc3-priorisation


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("numeros", nargs="*", help="numéros à prioriser (sinon : la file ouverte)")
    p.add_argument("--type", choices=["voirie", "eclairage", "proprete", "mobilier", "autre"])
    p.add_argument("--arrondissement", type=int, choices=range(1, 17), metavar="1-16")
    p.add_argument("--limite", type=int, default=50, help="taille de la file (1 à 50)")
    a = p.parse_args()

    s = load()
    cle = s.secret("backofficeApiKey") or sys.exit("SECRET_BACKOFFICE_API_KEY absent de .env")
    ws = workspace.find(Rest(s), s.conf["workspace"]["name"]) or sys.exit("workspace non déployé")
    base = f"{s.api_url}/workspaces/{ws['id']}/webhooks"

    def appel(slug, corps):
        r = httpx.post(f"{base}/{slug}", json=corps, headers={"x-api-key": cle}, timeout=300)
        if r.status_code != 200:
            sys.exit(f"{slug} : {r.status_code} {r.text}")
        return r.json()

    numeros = a.numeros
    if not numeros:
        filtre = {k: v for k, v in {"type": a.type, "arrondissement": a.arrondissement}.items() if v}
        numeros = [x["numero"] for x in appel("uc3-signalements-lister", filtre | {"limite": a.limite})["signalements"]]
    if not numeros:
        print("Aucun signalement ouvert pour ce filtre.")
        return

    print(f"{'numéro':<20} {'niv.':<4} {'score':>5}  adresse normalisée — raisons")
    for i in range(0, len(numeros), LOT):
        rep = appel("uc3-priorisation", {"numeros": numeros[i:i + LOT]})
        for x in rep["resultats"]:
            if "erreur" in x:
                print(f"{x['numero']:<20} {x['erreur']}")
            else:
                print(f"{x['numero']:<20} {x['niveau']:<4} {x['score']:>5}  {x['adresseNormalisee']} — "
                      + " ; ".join(x["raisons"]))
        print(f"→ {rep['traites']} traité(s), correlationId {rep['correlationId']} (trace dans Activity)")


if __name__ == "__main__":
    main()
