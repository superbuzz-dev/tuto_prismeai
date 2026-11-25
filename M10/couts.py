"""M10 — Coût des agents de la formation : tokens d'entrée et de sortie × prix du modèle → tableau par agent.

    python M10/couts.py                  # les dernières 24 h
    python M10/couts.py --periode 7d     # 7 derniers jours (ou 30d)

Pour chaque agent de la formation (nom en MX_…), client.analytics.get(agent_id, period=…) donne les tokens
d'entrée et de sortie et le coût calculé par la plateforme. On recalcule le coût avec les prix repères
du plan (relevés le 13/11/2026, $ par million de tokens), pour vérifier et pour comprendre d'où il vient.
"""
import argparse
import os
import re

from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

PRIX = {                                  # modèle → ($ entrée, $ sortie) par million de tokens
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.0, 10.0),
}

p = argparse.ArgumentParser()
p.add_argument("--periode", default="1d", choices=["1d", "7d", "30d"])   # une autre valeur vaudrait 30d, sans erreur
args = p.parse_args()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

print(f"Coût des agents MX_… sur {args.periode}\n")
print(f"{'Agent':40} {'modèle':18} {'appels':>6} {'entrée':>9} {'sortie':>7} {'calculé':>9} {'plateforme':>10}")
total = 0
par_modele = {}
for agent in client.agents.list():
    if not re.match(r"M\d+_", agent["name"]):
        continue
    resume = client.analytics.get(agent["id"], period=args.periode)["summary"]
    appels = resume["engagement"]["llm_calls"]
    if not appels:
        continue
    entree, sortie = resume["cost"]["tokens_input"], resume["cost"]["tokens_output"]
    pe, ps = PRIX.get(agent["model"], (0, 0))
    calcule = (entree * pe + sortie * ps) / 1_000_000          # tokens × prix
    plateforme = resume["cost"]["cost"]
    print(f"{agent['name'][:40]:40} {agent['model'][:18]:18} {appels:>6} {entree:>9} {sortie:>7} "
          f"{calcule:>8.4f}$ {plateforme:>9.4f}$")
    total += plateforme
    par_modele[agent["model"]] = par_modele.get(agent["model"], 0) + plateforme

print(f"\nTotal : {total:.4f} $")
for modele, cout in sorted(par_modele.items(), key=lambda x: -x[1]):
    print(f"  {modele:18} {cout:.4f} $  ({100 * cout / total:.0f} %)")
print("\nRepère (quiz Q8) : 100 000 tokens en entrée + 20 000 en sortie sur Sonnet = 0,20 $ + 0,20 $ = 0,40 $.")
