# M4 — Agent + guardrails (2 h)

L'agent « Démarches usagers » de M3 (sans protection) et une copie « Démarches usagers sécurisé »
(PII Detection, Prompt Injection Detection, Topic Guard, Toxicity Check, Hallucination Check), branchées sur le même RAG.
Le catalogue compte un 6e guardrail, Action Approval (validation humaine avant une action) : vu en M5.

- **A / Console** : dupliquer l'agent, activer les guardrails, passer la même batterie aux deux.
- **B / Code IDE** : script qui envoie la batterie aux deux agents et produit le tableau de comparaison.

Livrable : le tableau rempli et 3 constats.

## Code

```bash
python M4/deployer.py    # copie : prompt de M3 + garde-fous de agent-securise/agent.yml (✓/✗ affichés)
python M4/comparer.py    # batterie.yml aux deux agents → sorties/M4-comparaison.md
```
