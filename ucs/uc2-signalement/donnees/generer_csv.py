"""Génère des signalements historiques fictifs (M7 / M14) : même jeu à chaque exécution (graine fixe).

    python ucs/uc2-signalement/donnees/generer_csv.py              # 2000 lignes
    python ucs/uc2-signalement/donnees/generer_csv.py -n 200

Sortie : ucs/uc2-signalement/donnees/build/historique.csv (régénérable, ignoré par git).
Adresses : vraies voies de Marseille, numéros aléatoires ; aucune personne, aucune donnée réelle.
"""
import argparse
import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

ICI = Path(__file__).resolve().parent
SORTIE = ICI / "build" / "historique.csv"
COLONNES = list(yaml.safe_load((ICI / "schema.yml").read_text(encoding="utf-8"))["colonnes"])
ROOT = ICI.parent.parent.parent
SERVICES = yaml.safe_load((ROOT / "workspace" / "index.yml").read_text(encoding="utf-8"))[
    "config"]["value"]["signalement"]["services"]

VOIES = {
    1: ["La Canebière", "rue de la République", "cours Belsunce", "boulevard Longchamp"],
    2: ["quai du Lazaret", "rue de la Joliette", "boulevard des Dames"],
    3: ["boulevard National", "rue Loubon", "avenue Camille Pelletan"],
    4: ["boulevard de la Blancarde", "rue Saint-Pierre", "avenue des Chartreux"],
    5: ["boulevard Baille", "rue de Lodi", "avenue de Toulon"],
    6: ["rue Paradis", "cours Julien", "rue de Rome", "boulevard Notre-Dame"],
    7: ["corniche Kennedy", "boulevard Tellène", "rue d'Endoume"],
    8: ["avenue du Prado", "boulevard Michelet", "avenue de Mazargues"],
    9: ["boulevard de Sainte-Marguerite", "avenue de la Jarre", "chemin du Roy d'Espagne"],
    10: ["boulevard Rabatau", "avenue de la Capelette", "boulevard Mireille Lauze"],
    11: ["route des Camoins", "avenue de Saint-Menet", "boulevard de la Valbarelle"],
    12: ["avenue de Saint-Julien", "boulevard Bouge", "avenue des Caillols"],
    13: ["avenue de Château-Gombert", "chemin de Palama", "avenue de Frais Vallon"],
    14: ["avenue Salvador Allende", "chemin de Sainte-Marthe", "boulevard Danielle Casanova"],
    15: ["boulevard Henri Barnier", "chemin de la Madrague-Ville", "avenue de Saint-Antoine"],
    16: ["rue Le Chatelier", "boulevard Grawitz", "avenue de l'Estaque"],
}
DESCRIPTIONS = {
    "voirie": ["Nid-de-poule sur la chaussée", "Trottoir défoncé", "Plaque d'égout descellée", "Affaissement de la chaussée"],
    "eclairage": ["Lampadaire éteint", "Lampadaire qui clignote", "Éclairage allumé en plein jour"],
    "proprete": ["Dépôt sauvage d'encombrants", "Tags sur un mur", "Poubelles débordantes", "Déchets sur le trottoir"],
    "mobilier": ["Banc cassé", "Panneau de signalisation tombé", "Barrière arrachée", "Poubelle publique arrachée"],
    "autre": ["Arbre menaçant de tomber", "Fuite d'eau sur la voie publique", "Bouche d'incendie qui fuit"],
}
POIDS_TYPES = {"voirie": 35, "eclairage": 20, "proprete": 30, "mobilier": 10, "autre": 5}


def ligne(rng: random.Random, maintenant: datetime) -> dict:
    t = rng.choices(list(POIDS_TYPES), weights=list(POIDS_TYPES.values()))[0]
    arr = rng.randint(1, 16)
    cree = maintenant - timedelta(days=rng.uniform(0, 365), hours=rng.uniform(0, 24))
    age = (maintenant - cree).days
    # plus un signalement est ancien, plus il a de chances d'être traité
    p_resolu = min(0.9, age / 120)
    statut = rng.choices(["resolu", "rejete", "en_cours", "nouveau"],
                         weights=[p_resolu * 0.92, p_resolu * 0.08, (1 - p_resolu) * 0.5, (1 - p_resolu) * 0.5])[0]
    danger = rng.random() < 0.06
    maj = cree if statut == "nouveau" else cree + timedelta(days=rng.uniform(0, max(1, age)))
    return {
        "numero": f"SIG-{cree:%Y%m%d}-{rng.getrandbits(24):06X}",
        "type": t,
        "adresse": f"{rng.randint(1, 180)} {rng.choice(VOIES[arr])}, 130{arr:02d} Marseille",
        "arrondissement": arr,
        "description": rng.choice(DESCRIPTIONS[t]),
        "service": SERVICES.get(t, SERVICES["autre"]),
        "priorite": {"voirie": 2, "eclairage": 2}.get(t, 1) + (2 if danger else 0),
        "danger": danger,
        "statut": statut,
        "canal": "historique",
        "creeLe": cree.isoformat(timespec="seconds"),
        "creeLeTs": int(cree.timestamp() * 1000),
        "majLe": maj.isoformat(timespec="seconds"),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-n", type=int, default=2000)
    p.add_argument("--graine", type=int, default=13)
    a = p.parse_args()
    rng = random.Random(a.graine)
    maintenant = datetime(2026, 11, 20, 8, 0, tzinfo=timezone.utc)   # fixe : même fichier à chaque fois
    lignes = [ligne(rng, maintenant) for _ in range(a.n)]
    assert len({x["numero"] for x in lignes}) == len(lignes), "numéros en double : changer de graine"
    SORTIE.parent.mkdir(exist_ok=True)
    with SORTIE.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES)
        w.writeheader()
        w.writerows(lignes)
    print(f"{len(lignes)} signalements → {SORTIE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
