"""M13 — Dialoguer avec l'Atelier de prompts dans le terminal (une conversation sur plusieurs tours).

    python M13/atelier.py

Décrire une intention (« je dois répondre à des réclamations d'usagers »), répondre aux questions de l'agent.
Quand l'agent livre une fiche, le script propose de l'enregistrer dans M13/bibliotheque/<name>.md ;
on la relit, puis on la publie : python M13/publier_bibliotheque.py.
Ligne vide ou « fin » pour quitter.
"""
import os
import re
from pathlib import Path

import yaml
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
agent = next(a for a in client.agents.list() if a["name"] == "M13_Atelier de prompts_code")
bibliotheque = Path(__file__).parent / "bibliotheque"


def extraire_fiche(texte):
    """La fiche dans la réponse : de « ---\nname: » jusqu'à la fin des consignes d'usage (ou None)."""
    debut = texte.find("---\nname:")
    if debut < 0 or "## Consignes d'usage" not in texte[debut:]:
        return None
    fiche = texte[debut:]
    consignes = fiche.find("## Consignes d'usage")
    # Fin : la fin du bloc de code (```) ou un séparateur « --- » après les consignes, sinon la fin du texte
    fins = [i for i in (fiche.find("\n```", consignes), fiche.find("\n---", consignes)) if i > 0]
    return fiche[:min(fins)].strip() if fins else fiche.strip()


def proposer_enregistrement(fiche):
    """Enregistre la fiche dans bibliotheque/<name>.md si l'utilisateur le veut."""
    try:
        nom = yaml.safe_load(fiche.split("---\n", 2)[1])["name"]
    except Exception:
        print("  (fiche illisible : en-tête YAML invalide, non enregistrée)")
        return
    fichier = bibliotheque / f"{nom}.md"
    existe = " (remplace la fiche existante)" if fichier.exists() else ""
    if input(f"  Enregistrer dans M13/bibliotheque/{nom}.md{existe} ? (o/n) ").strip().lower() == "o":
        fichier.write_text(fiche + "\n", encoding="utf-8")
        print("  Enregistrée. À relire, puis : python M13/publier_bibliotheque.py\n")


# Une conversation : chaque message y est rattaché (contextId), l'agent se souvient des tours précédents
conv = client.conversations.create(agent["id"])
print("Atelier de prompts — décrivez ce que vous voulez faire faire à une IA (ligne vide pour quitter).\n")

while (texte := input("vous > ").strip()) and texte.lower() != "fin":
    task = client.agents.messages.send(agent["id"], message={
        "parts": [{"text": texte}],
        "contextId": conv["id"],
    })["task"]
    # Les outils appelés (ici : la bibliothèque), pour voir ce que fait l'agent en coulisses
    for appel in task.get("tool_calls") or []:
        if appel.get("status") == "completed":     # chaque appel figure 2 fois : pending puis completed
            print(f"  [outil] {appel['name']} {appel['arguments']}")
    reponse = task["output"]["messages"][-1]["parts"][0]["text"]

    # Un long bloc de la réponse (souvent la fiche) peut être rangé à part par la plateforme, en « artefact » :
    # le texte ne contient alors que <pr-artifact id="…" />. On va chercher son contenu pour le remettre en place.
    for art_id in re.findall(r'<pr-artifact id="([^"]+)"\s*/>', reponse):
        contenu = client.artifacts.get(art_id)["content"]
        reponse = reponse.replace(f'<pr-artifact id="{art_id}" />', f"\n{contenu.strip()}\n")
    print("\natelier >", reponse, "\n")

    if fiche := extraire_fiche(reponse):
        proposer_enregistrement(fiche)
