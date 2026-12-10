"""M10 — Le Rédacteur des frais en Haiku, puis en Sonnet : comparer coût et qualité sur les 3 tickets, puis revenir.

    python M10/redacteur_modeles.py

L'agent « M10_Frais - Rédacteur_code » (copie du Rédacteur de M6, propre à M10) reçoit ce que la chaîne lui
transmet : la dépense et la décision du contrôle (cas.yml). Chaque réponse porte son usage
(task.usage : tokens d'entrée, de sortie, coût) : on compare les deux modèles, puis on remet Haiku.
Les textes sont écrits dans sorties/M10-redacteur_code.md pour juger la qualité côte à côte.
"""
import os
from pathlib import Path

import yaml
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

theme = "Rédaction"   # thème du module : son filtre dans l'Explorer de Secure Chat

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
cas = yaml.safe_load((Path(__file__).parent / "cas.yml").read_text(encoding="utf-8"))
modeles = ["claude-haiku-5-5", "claude-sonnet-5-5"]

# ---------------------------------------------------------------- 1. L'agent (Haiku au départ)
nom = "M10_Frais - Rédacteur_code"
agent = next((a for a in client.agents.list() if a["name"] == nom), None)
if agent is None:
    agent = client.agents.create(
        name=nom,
        description="Rédige la réponse au salarié à partir de la décision de contrôle.",
        profile="simple",
        model=modeles[0],
        temperature=0.3,
        instructions=(
            "Tu rédiges un court message au salarié qui a soumis une note de frais.\n\n"
            "À partir de la dépense et de la décision de contrôle :\n"
            "- annonce la décision (acceptée, refusée ou en attente de vérification),\n"
            "- rappelle le montant et la date,\n"
            "- explique le motif en une phrase,\n"
            "- reste cordial et bref (5 lignes max)."
        ),
    )
    print("Agent créé :", nom)

# Thème : étiquette sur la carte (category) et filtre au-dessus de la grille (tags) dans l'Explorer de Secure Chat
client.agents.update(agent["id"], category=theme, tags=[theme])

# ---------------------------------------------------------------- 2. Les 3 tickets avec chaque modèle
resultats = {}                                   # (modèle, cas) → usage, texte
for modele in modeles:
    client.agents.update(agent["id"], model=modele)
    client.agents.publish(agent["id"])           # un message part vers la version PUBLIÉE : republier
    for c in cas:
        task = client.agents.messages.send(agent["id"], message={"parts": [{"text": c["message"]}]})["task"]
        resultats[modele, c["nom"]] = (task["usage"], task["output"]["messages"][-1]["parts"][0]["text"])
    print("Mesuré :", modele)

# Revenir à Haiku : le plus petit modèle qui suffit
client.agents.update(agent["id"], model=modeles[0])
client.agents.publish(agent["id"])
print("Agent remis en", modeles[0])

# ---------------------------------------------------------------- 3. Le tableau, et les textes
print(f"\n{'Ticket':22} {'modèle':18} {'entrée':>7} {'sortie':>7} {'coût':>10}")
totaux = {}
for (modele, nom_cas), (usage, _) in resultats.items():
    print(f"{nom_cas:22} {modele:18} {usage['input_tokens']:>7} {usage['output_tokens']:>7} {usage['cost']:>9.5f}$")
    totaux[modele] = totaux.get(modele, 0) + usage["cost"]
print()
for modele, total in totaux.items():
    print(f"Total {modele:18} {total:.5f} $   → pour 1000 notes de frais : {total / len(cas) * 1000:.2f} $")
print(f"Sonnet coûte {totaux[modeles[1]] / totaux[modeles[0]]:.0f} fois plus cher que Haiku sur ces tickets.")

sortie = Path("sorties") / "M10-redacteur_code.md"
sortie.parent.mkdir(exist_ok=True)
with sortie.open("w", encoding="utf-8") as f:
    f.write("# M10 — Le Rédacteur en Haiku et en Sonnet\n")
    for c in cas:
        f.write(f"\n## {c['nom']}\n\n> {c['message'].strip().replace(chr(10), chr(10) + '> ')}\n")
        for modele in modeles:
            usage, texte = resultats[modele, c["nom"]]
            f.write(f"\n### {modele} ({usage['cost']:.5f} $)\n\n{texte}\n")
    f.write("\n## Recommandation\n\n_À compléter : quel modèle, pourquoi._\n")
print("Textes côte à côte :", sortie)
