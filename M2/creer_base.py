"""M2 — Base Knowledges « support-prisme-ai » : la doc et la FAQ Prisme.ai, ajoutées par URL.

    python M2/creer_base.py

La plateforme télécharge et indexe chaque page elle-même (fetch_url). Relançable :
une page déjà présente n'est pas rajoutée.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from commun import base_par_nom, client  # noqa: E402

NOM = "support-prisme-ai"
PAGES = [   # « .md » : la page en Markdown, sans menus
    "https://docs.prisme.ai/resources/support/faq.md",
    "https://docs.prisme.ai/resources/support/common-issues.md",
    "https://docs.prisme.ai/products/agent-factory/creating-agents.md",
    "https://docs.prisme.ai/products/agent-factory/instructions.md",
    "https://docs.prisme.ai/products/agent-factory/capabilities.md",
    "https://docs.prisme.ai/storage/knowledge-bases/create-a-knowledge-base.md",
    "https://docs.prisme.ai/api-reference/authentication.md",
]

c = client()
kb = c.knowledge_bases
base = base_par_nom(c, NOM) or kb.create(name=NOM, description="Documentation et FAQ Prisme.ai (M2)")
print(f"Base {NOM} : {base['id']}")

deja = {d.get("source_url") for d in kb.documents.list(base["id"], limit=200)}
for url in PAGES:
    if url in deja:
        print("  déjà présente :", url)
    else:
        kb.documents.add(base["id"], fetch_url=url)
        print("  ajoutée :", url)

print("Indexation…", end="", flush=True)
for _ in range(60):
    n = kb.get(base["id"]).get("document_counts") or {}
    if n.get("queued", 0) + n.get("in_progress", 0) == 0:
        break
    print(".", end="", flush=True)
    time.sleep(5)
print(f"\n{n.get('completed')} pages prêtes, {n.get('failed')} en échec")
