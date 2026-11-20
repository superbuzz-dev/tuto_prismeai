"""Déploie la solution « Services de la Ville de Marseille » : workspace puis agents des UCs.

    python scripts/deploy.py                       # tout (UCs listés dans config/<env>.yml)
    python scripts/deploy.py --uc uc0-expert-prisme
    python scripts/deploy.py --dry-run             # simulation : lit tout, n'écrit rien
    python scripts/deploy.py --env recette         # autre environnement (config/recette.yml)

Relançable sans doublon : workspace retrouvé par son nom, agents et bases par l'id enregistré
dans la config du workspace (config.value.deployedAgents / knowledgeBases).
Un UC avec RAG (uc1-demarches) demande d'abord son ingestion : ucs/<uc>/pipeline/ingest.py --envoyer.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from prismeai_tuto import agents, workspace  # noqa: E402
from prismeai_tuto.client import ApiError, Rest, sdk  # noqa: E402
from prismeai_tuto.settings import ROOT, load, secret_env_var  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--uc", action="append", help="UC à déployer (répétable) ; défaut : tous ceux de la config")
    p.add_argument("--dry-run", action="store_true", help="simulation, aucune écriture")
    p.add_argument("--env", help="environnement (défaut : TUTO_ENV ou dev)")
    args = p.parse_args()

    s = load(args.env)
    rest, client = Rest(s), sdk(s)
    conf = s.conf
    ucs = args.uc or conf.get("ucs", [])
    inconnus = [u for u in ucs if not (ROOT / "ucs" / u / "agent").is_dir()]
    if inconnus:
        sys.exit(f"UC sans dossier ucs/<uc>/agent : {inconnus}")

    print(f"Environnement : {s.env} — {s.api_url}" + ("  [SIMULATION]" if args.dry_run else ""))

    # 1. Workspace
    definition = workspace.load_definition()
    ws, cree = workspace.ensure(rest, conf["workspace"]["name"], conf["workspace"]["description"], args.dry_run)
    if ws is None:
        print(f"Workspace « {conf['workspace']['name']} » absent : il sera créé (simulation, on s'arrête là).")
        return
    print(f"Workspace {'créé' if cree else 'existant'} : {ws['name']} ({ws['id']})")

    secrets = {}
    for name in conf.get("secrets", []):
        val = s.secret(name)
        if val:
            secrets[name] = val
        else:
            print(f"  ⚠ secret {name} non envoyé : {secret_env_var(name)} vide dans .env")
    workspace.push(rest, ws["id"], definition, secrets, args.dry_run)

    # 2. Agents, dans l'ordre de la config
    # Contexte des gabarits {{ … }} des agent.yml. `secrets` : pour les en-têtes des outils function
    # (la valeur est alors stockée dans la config de l'agent : réservé aux clés propres à ces webhooks).
    # `collections` : ids des collections du produit Collections (config.value.collections, écrit par
    # ucs/uc2-signalement/variante_b/importer.py), pour l'URL d'un serveur MCP limité à une collection.
    config = workspace.get_config(rest, ws["id"])
    ctx = {"models": conf.get("models", {}), "workspace_id": ws["id"], "api_url": s.api_url,
           "webhooks": workspace.webhooks_url(rest, ws["id"]), "secrets": secrets,
           "collections": config.get("collections") or {}}
    deployed = dict(config.get("deployedAgents") or {})
    kbs = config.get("knowledgeBases") or {}          # écrit par l'ingestion RAG (ucs/<uc>/pipeline)
    for uc in ucs:
        print(f"{uc}")
        d = agents.load(ROOT / "ucs" / uc / "agent", ctx)

        def enregistrer(agent_id, uc=uc):
            deployed[uc] = agent_id
            workspace.merge_config(rest, ws["id"], {"deployedAgents": {uc: agent_id}})

        agents.deploy(client, d, deployed.get(uc), deployed, kbs, args.dry_run, on_created=enregistrer)

    print("Terminé." if not args.dry_run else "Simulation terminée : rien n'a été écrit.")


if __name__ == "__main__":
    try:
        main()
    except ApiError as e:
        sys.exit(f"Erreur API : {e}")
