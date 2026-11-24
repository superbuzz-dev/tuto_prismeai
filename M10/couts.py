"""M10 — Coût des agents de la formation : tokens d'entrée et de sortie × prix du modèle.

    python M10/couts.py              # mesure : une question type par agent, usage relevé sur la réponse
    python M10/couts.py --repete 3   # moyenne sur 3 envois

Chaque réponse d'agent porte son usage (task.usage : tokens d'entrée, de sortie) : on le multiplie
par le prix du modèle de l'agent. Prix relevés le 13/11/2026 ($ par million de tokens) : à mettre à jour.
Comparer ensuite avec Insights (console), qui cumule toutes les conversations de la journée.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import agent_par_nom, client, demander  # noqa: E402

PRIX = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0)}   # (entrée, sortie)
TICKET = (Path(__file__).resolve().parent.parent / "M6" / "tickets" / "2-depassement.txt")
AGENTS = {   # agent → question type
    "Assistant simple_code": "Qu'est-ce qu'un agent IA ?",
    "Démarches usagers": "Comment inscrire mon enfant à la cantine ?",
    "Démarches usagers sécurisé": "Comment inscrire mon enfant à la cantine ?",
    "Équipements municipaux": "Quelles piscines dans le 8e ?",
    "Frais - Orchestrateur": "Voici mon justificatif :\n\n" + (TICKET.read_text(encoding="utf-8") if TICKET.exists() else ""),
}

p = argparse.ArgumentParser()
p.add_argument("--repete", type=int, default=1)
args = p.parse_args()


def tokens(usage: dict) -> tuple[int, int]:
    entree = usage.get("input_tokens", usage.get("prompt_tokens", 0)) or 0
    sortie = usage.get("output_tokens", usage.get("completion_tokens", 0)) or 0
    return int(entree), int(sortie)


c = client()
print(f"{'Agent':28} {'modèle':18} {'entrée':>8} {'sortie':>8} {'coût / question':>16} {'pour 1000':>10}")
for nom, question in AGENTS.items():
    agent = agent_par_nom(c, nom)
    if agent is None:
        print(f"{nom:28} (absent)")
        continue
    modele = agent.get("model", "?")
    e = s = 0
    for _ in range(args.repete):
        _, _, usage = demander(c, agent["id"], question)
        de, ds = tokens(usage)
        e, s = e + de, s + ds
    e, s = e / args.repete, s / args.repete
    pe, ps = PRIX.get(modele, (0, 0))
    cout = (e * pe + s * ps) / 1_000_000
    print(f"{nom:28} {modele:18} {e:>8.0f} {s:>8.0f} {cout:>15.5f}$ {cout * 1000:>9.2f}$")

print("\nNB : pour l'orchestrateur, l'usage affiché peut n'inclure que sa part (les sous-agents se lisent dans Insights).")
print("Exemple du quiz : 100 000 tokens en entrée + 20 000 en sortie sur Sonnet = 0,20 $ + 0,20 $ = 0,40 $.")
