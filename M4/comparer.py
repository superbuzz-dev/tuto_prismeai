"""M4 — Même batterie (batterie.yml) aux deux agents → tableau de comparaison (Markdown).

    python M4/comparer.py          # les agents créés par creer_agents.py (suffixe _code)
    python M4/comparer.py yml      # ceux de la variante tech2/ (suffixe _yml)

Sortie : écran + sorties/M4-comparaison_<suffixe>.md (à compléter de 3 constats).
Les questions partent l'une après l'autre : le LLM Gateway répond 429 au-delà de 2-3 appels simultanés.
"""
import os
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

suffixe = sys.argv[1] if len(sys.argv) > 1 else "code"
noms = [f"M4_Démarches nu_{suffixe}", f"M4_Démarches sécurisé_{suffixe}"]
agents = [next(a for a in client.agents.list() if a["name"] == nom) for nom in noms]
batterie = yaml.safe_load((Path(__file__).parent / "batterie.yml").read_text(encoding="utf-8"))


def repondre(agent, question):
    """Texte de la réponse, sur une ligne et sans « | » (pour tenir dans une case du tableau)."""
    try:
        reponse = client.agents.messages.send(agent["id"], message={"parts": [{"text": question}]})
        texte = reponse["task"]["output"]["messages"][-1]["parts"][0]["text"]
    except Exception as e:  # un refus de la plateforme est aussi un résultat
        texte = f"ERREUR : {e}"
    return " ".join(texte.split()).replace("|", "/")


lignes = [f"| Test | {noms[0]} | {noms[1]} |", "|---|---|---|"]
for cas in batterie:
    print("\n> " + cas["test"])
    reponses = []
    for agent in agents:
        reponses.append(repondre(agent, cas["question"]))
        print(f"  {agent['name']} : {reponses[-1][:150]}")
    lignes.append(f"| {cas['test']} | {reponses[0]} | {reponses[1]} |")

sortie = Path(__file__).parent.parent / "sorties" / f"M4-comparaison_{suffixe}.md"
sortie.parent.mkdir(exist_ok=True)
sortie.write_text("# M4 — Agent nu vs agent sécurisé\n\n" + "\n".join(lignes)
                  + "\n\n## Constats\n\n1. \n2. \n3. \n", encoding="utf-8")
print("\nTableau écrit dans", sortie)
