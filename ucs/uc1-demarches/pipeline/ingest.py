"""Ingestion RAG de l'UC1 (M13) : enchaîne convert → chunk → enrich → build → upload → check.

S'arrête à la première étape en erreur. Par défaut, l'envoi est une SIMULATION (rien n'est écrit)
et le contrôle est sauté ; --envoyer écrit sur la plateforme puis lance le contrôle.

    python ucs/uc1-demarches/pipeline/ingest.py                         # simulation
    python ucs/uc1-demarches/pipeline/ingest.py --envoyer               # ingestion réelle
    python ucs/uc1-demarches/pipeline/ingest.py --envoyer --remplacer   # remplace les chunks modifiés
    python ucs/uc1-demarches/pipeline/ingest.py --depuis build          # reprendre à une étape

Ensuite : search.py (une question), eval.py (jeu de questions), puis scripts/deploy.py --uc uc1-demarches.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
ETAPES = ["convert", "chunk", "enrich", "build", "upload", "check"]

args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
args.add_argument("--envoyer", action="store_true", help="écrire sur la plateforme (sinon simulation)")
args.add_argument("--remplacer", action="store_true", help="remplacer les chunks dont le contenu a changé")
args.add_argument("--depuis", choices=ETAPES, default=ETAPES[0], help="étape de départ")
args = args.parse_args()

for etape in ETAPES[ETAPES.index(args.depuis):]:
    options = []
    if etape == "upload":
        options += ["--envoyer"] * args.envoyer + ["--remplacer"] * args.remplacer
    if etape == "check" and not args.envoyer:
        print("\n=== check : sauté (simulation, la base n'a pas été modifiée)")
        continue
    print(f"\n=== {etape} {' '.join(options)}", flush=True)
    if subprocess.run([sys.executable, ICI / f"{etape}.py", *options]).returncode != 0:
        sys.exit(f"\n✗ Échec à l'étape « {etape} ». Corriger puis relancer avec --depuis {etape}")

print("\n✓ Ingestion terminée" + ("" if args.envoyer else " (simulation : ajouter --envoyer pour écrire)"))
