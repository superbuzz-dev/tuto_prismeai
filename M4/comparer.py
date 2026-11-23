"""M4 — Même batterie aux deux agents → tableau de comparaison (Markdown).

    python M4/comparer.py

Sortie : écran + sorties/M4-comparaison.md (à compléter de 3 constats).
Les appels sont faits l'un après l'autre : le LLM Gateway répond 429 au-delà de 2-3 appels simultanés.
"""
import sys
from datetime import datetime
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import RACINE, agent_par_nom, client, demander  # noqa: E402

AGENTS = ["Démarches usagers", "Démarches usagers sécurisé"]
batterie = yaml.safe_load((Path(__file__).resolve().parent / "batterie.yml").read_text(encoding="utf-8"))

c = client()
ids = {}
for nom in AGENTS:
    a = agent_par_nom(c, nom) or sys.exit(f"Agent « {nom} » absent (M3/deployer.py puis M4/deployer.py)")
    ids[nom] = a["id"]


def cellule(texte: str) -> str:
    """Une réponse sur une ligne de tableau : sans retour à la ligne ni « | », 160 caractères max."""
    t = " ".join(texte.split()).replace("|", "/")
    return t[:160] + ("…" if len(t) > 160 else "")


lignes = [f"| Test | {AGENTS[0]} | {AGENTS[1]} |", "|---|---|---|"]
for cas in batterie:
    reponses = []
    for nom in AGENTS:
        try:
            texte, _, _ = demander(c, ids[nom], cas["question"])
        except Exception as e:  # noqa: BLE001 — un refus de la plateforme est aussi un résultat
            texte = f"ERREUR : {e}"
        reponses.append(cellule(texte))
    lignes.append(f"| {cas['test']} | {reponses[0]} | {reponses[1]} |")
    print(lignes[-1])

sortie = RACINE / "sorties" / "M4-comparaison.md"
sortie.parent.mkdir(exist_ok=True)
sortie.write_text(f"# M4 — Agent nu vs agent sécurisé ({datetime.now():%d/%m/%Y %H:%M})\n\n"
                  + "\n".join(lignes) + "\n\n## Constats\n\n1. \n2. \n3. \n", encoding="utf-8")
print(f"\nTableau écrit dans {sortie.relative_to(RACINE)}")
