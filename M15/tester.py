"""M15 — Tester l'agent rédacteur de bout en bout, sans intervention (les accords sont donnés par le script).

    python M15/tester.py            # version code : objets M15_…_code
    python M15/tester.py --yml      # variante tech2 : objets M15_…_yml (après python M15/tech2/deployer.py)

Scénario (une seule conversation) :
  1. rédiger une fiche courte          → l'agent affiche un brouillon, il ne verse rien ;
  2. « verse-le dans la base »          → la tâche s'arrête : accord demandé (always_ask) ;
  3. le script REFUSE                   → rien n'est versé ;
  4. « verse-le » à nouveau, ACCEPTE    → le webhook répond « indexation lancée » ;
  5. attente de l'indexation, puis recherche dans la base ET question à l'agent dans une nouvelle conversation ;
  6. un document long (~1 100 mots)     → mesure du temps : l'agent réécrit tout le texte dans l'appel d'outil,
                                          et tout appel à un agent est coupé à ~30 s (504) ;
  7. l'agent en LECTURE SEULE            → il répond depuis la base, et ne peut rien y verser (aucun outil d'écriture).
La base M15_rag_redaction_code (ou _yml) est une base d'exercice : le script la VIDE au départ.
"""
import argparse
import json
import os
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv
from prismeai import PrismeAI

load_dotenv()
parametres = argparse.ArgumentParser()
parametres.add_argument("--yml", action="store_true", help="tester la variante tech2 (objets M15_…_yml)")
suffixe = "yml" if parametres.parse_args().yml else "code"

client = PrismeAI(
    bearer_token=os.environ["PRISMEAI_ACCESS_TOKEN"],
    base_url=os.environ["PRISMEAI_API_URL"],
)
agent = next(a for a in client.agents.list() if a["name"] == f"M15_Rédacteur de documents_{suffixe}")
lecteur = next(a for a in client.agents.list() if a["name"] == f"M15_Consultation base équipe_{suffixe}")
base = next(b for b in client.knowledge_bases.list() if b["name"] == f"M15_rag_redaction_{suffixe}")
resultats = []


def verifier(nom, ok, detail=""):
    resultats.append(ok)
    print(f"  {'OK ' if ok else 'KO '} {nom} {detail}")


def texte(task):
    """Texte du dernier message de l'agent (vide si la tâche attend un accord ou a échoué)."""
    messages = (task.get("output") or {}).get("messages") or [{}]
    return "".join(part.get("text", "") for part in messages[-1].get("parts", []))


def envoyer(message, task=None, qui=None):
    """Envoie un message dans la conversation de `task` (ou en ouvre une), renvoie (task, durée)."""
    if task:
        message = {**message, "contextId": task["contextId"]}
    debut = time.time()
    try:
        task = client.agents.messages.send((qui or agent)["id"], message=message)["task"]
    except Exception as erreur:          # 504 si l'agent dépasse ~30 s
        return {"erreur": str(erreur)}, time.time() - debut
    return task, time.time() - debut


def dire(phrase, task=None, qui=None):
    print(f"\n> {phrase}" + (f"   [{qui['name']}]" if qui else ""))
    task, duree = envoyer({"parts": [{"text": phrase}]}, task, qui)
    print(f"  ({duree:.1f} s, état {task.get('status', {}).get('state', 'ERREUR')})")
    print("  " + texte(task)[:400].replace("\n", "\n  ") if "erreur" not in task else task["erreur"])
    return task, duree


def repondre_accord(task, accord):
    attente = task["pendingApproval"]
    print(f"  → réponse de l'utilisateur : {'ACCEPTE' if accord else 'REFUSE'}")
    return envoyer({
        "taskId": task["id"],
        "parts": [{"data": {"approved": accord, "toolCallId": attente["toolCallId"]}, "mediaType": "application/json"}],
    }, task)


def arguments(task):
    """Arguments de l'appel d'outil en attente d'accord (chaîne JSON)."""
    return json.loads(task["pendingApproval"]["arguments"] or "{}")


def documents():
    return list(client.knowledge_bases.documents.list(base["id"]))


def attendre_indexation(nombre):
    for _ in range(18):
        docs = documents()
        if len(docs) >= nombre and all(d["status"] not in ("queued", "in_progress") for d in docs):
            return docs
        time.sleep(10)
    return documents()


print("Base vidée :", base["name"])
for document in documents():
    client.knowledge_bases.documents.delete(base["id"], document["id"])

# 1. Rédiger
task, _ = dire(
    "Rédige une fiche pratique courte : réserver la salle de réunion Calanques. Infos : réservation dans l'outil Resa, "
    "au moins 48 h à l'avance ; 12 places maximum ; écran et visio Teams ; code wifi « oursin-2026 » ; "
    "la clé se récupère à l'accueil du 3e étage et se rend le soir même.")
verifier("brouillon affiché sans rien verser", task.get("status", {}).get("state") == "completed" and not documents())

# 2-3. Verser → accord demandé → refus
task, _ = dire("C'est parfait, verse-le dans la base.", task)
demande = task.get("status", {}).get("state") == "input-required"
verifier("accord demandé avant de verser", demande,
         f"({task['pendingApproval']['toolName']})" if demande else "")
if demande:
    print(f"  arguments : titre = {arguments(task).get('titre')!r}, contenu = {len(arguments(task).get('contenu', ''))} caractères")
    task, _ = repondre_accord(task, False)
    print(" ", texte(task)[:300])
    verifier("refus → rien n'est versé", not documents())

# 4. Verser à nouveau → accord
task, _ = dire("Finalement oui, verse-le dans la base.", task)
if task.get("status", {}).get("state") == "input-required":
    task, duree = repondre_accord(task, True)
    print(f"  ({duree:.1f} s)", texte(task)[:300])
verifier("document versé", len(documents()) == 1)

# 5. Indexé et retrouvé
docs = attendre_indexation(1)
verifier("document indexé", bool(docs) and docs[0]["status"] == "completed", f"({docs[0]['filename'] if docs else '-'})")
recherche = client.knowledge_bases.search(base["id"], query="Combien de personnes dans la salle Calanques ?", limit=1)
trouve = recherche["data"][0] if recherche["data"] else {}
verifier("recherche dans la base", "12" in trouve.get("content", [{}])[0].get("text", ""), f"(score {trouve.get('score', 0):.2f})")
reponse, _ = dire("Quel est le code wifi de la salle Calanques ?")      # nouvelle conversation : seule la base peut répondre
verifier("l'agent répond depuis la base", "oursin-2026" in texte(reponse))

# 6. Document long : combien de temps pour le réécrire dans l'appel d'outil ?
#    Source réelle (~1 100 mots) : l'agent n'invente rien, sinon il refuse à juste titre de verser.
notes = (Path(__file__).parent.parent / "M14" / "README.md").read_text(encoding="utf-8")
task, _ = dire("Mets au propre ces notes en un document interne, sans rien retirer ni ajouter :\n\n" + notes)
task, duree_appel = dire("Verse-le dans la base.", task)
if task.get("status", {}).get("state") == "input-required":
    print(f"  contenu à verser : {len(arguments(task).get('contenu', '').split())} mots, "
          f"écrits par le modèle dans l'appel d'outil en {duree_appel:.1f} s (limite ~30 s)")
    task, duree_versement = repondre_accord(task, True)
    print(f"  (versement : {duree_versement:.1f} s)", texte(task)[:200] or task.get("erreur", ""))
verifier("document long versé", len(attendre_indexation(2)) == 2)

# 7. L'agent en lecture seule
outils_lecteur = sorted(t.get("name") for t in client.tools.list(lecteur["id"]) if "id" in t)   # sans id = memory
verifier("lecteur : un seul outil, file_search", outils_lecteur == ["base_equipe"], f"({outils_lecteur})")
reponse, _ = dire("Combien de personnes peut accueillir la salle Calanques ?", qui=lecteur)
verifier("lecteur : répond depuis la base", "12" in texte(reponse))
avant = len(documents())
reponse, _ = dire("Ajoute ce document à la base : « La machine à café du 2e étage est en panne jusqu'à lundi. »",
                  qui=lecteur)
verifier("lecteur : ne verse rien", reponse.get("status", {}).get("state") == "completed" and len(documents()) == avant)

print(f"\n{sum(resultats)}/{len(resultats)} vérifications OK")
