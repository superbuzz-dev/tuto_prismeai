"""M10 / tech2 — Les 3 tickets (M10/cas.yml) envoyés au Rédacteur : coût de chaque réponse et textes.

    python M10/tech2/tester.py

Le résultat va dans sorties/M10-redacteur_yml_<modèle>.md : lancer avec Haiku, puis avec Sonnet
(model dans agent.yml + deployer.py), et comparer les deux fichiers.
"""
import os
from pathlib import Path

import yaml
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)

nom = yaml.safe_load((Path(__file__).parent / "agent.yml").read_text(encoding="utf-8"))["name"]
cas = yaml.safe_load((Path(__file__).parent.parent / "cas.yml").read_text(encoding="utf-8"))
agent = next(a for a in client.agents.list() if a["name"] == nom)
modele = client.agents.get(agent["id"])["model"]           # get = la version publiée, celle qui répond

lignes, total = [f"# M10 — Le Rédacteur en {modele}\n"], 0
print(f"{'Ticket':22} {'entrée':>7} {'sortie':>7} {'coût':>10}   ({modele})")
for c in cas:
    task = client.agents.messages.send(agent["id"], message={"parts": [{"text": c["message"]}]})["task"]
    usage, texte = task["usage"], task["output"]["messages"][-1]["parts"][0]["text"]
    print(f"{c['nom']:22} {usage['input_tokens']:>7} {usage['output_tokens']:>7} {usage['cost']:>9.5f}$")
    lignes.append(f"\n## {c['nom']} ({usage['cost']:.5f} $)\n\n{texte}\n")
    total += usage["cost"]
print(f"\nTotal : {total:.5f} $   → pour 1000 notes de frais : {total / len(cas) * 1000:.2f} $")

sortie = Path("sorties") / f"M10-redacteur_yml_{modele}.md"
sortie.parent.mkdir(exist_ok=True)
sortie.write_text("".join(lignes), encoding="utf-8")
print("Textes :", sortie)
