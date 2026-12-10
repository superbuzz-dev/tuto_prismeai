# M14 — Aider un utilisateur novice dans un agent métier (hors plan)

Un agent métier (« Démarches Marseille ») qui aide lui-même un utilisateur novice, sans l'envoyer vers un agent
de support séparé. Toutes les aides que propose la plateforme sont réunies dans un seul agent. Chaque aide affiche
un **badge** qui dit **d'où elle vient**.

```
 Avant d'écrire                    Pendant la conversation (skill « aide_novice » activé)
 ──────────────                    ──────────────────────────────────────────────────────
 carte Explorer : description      🧭 Aide de l'agent     ← fiche d'aide dans instructions.md
 suggestions cliquables (starters) 📘 Guide utilisateur   ← outil guide_agent (base M14_guide_code = guide.md)
                                   💡 Exemples            ← outil exemples (Prompt Library de l'agent = exemples.yml)
                                   🛟 Support Prisme.ai   ← sous-agent M14_Support Prisme.ai_code (base prisme-docs)
                                   🔗 Guide complet       ← page web publique (guide.md), lien en fin de chaque aide
 Réponse métier (sans badge)       ← outil demarches_marseille (base M14_rag_vdm_code = M3/documents)
```

## Les solutions, de la plus visible à la plus profonde

| # | Solution | Où on la règle | Ce que voit le novice | Badge |
|---|---|---|---|---|
| 1 | **Description** | `description` de l'agent | la carte de l'agent dans l'Explorer, et l'accueil de la conversation | – |
| 2 | **Suggestions de démarrage** | `starters` de l'agent | 4 boutons cliquables à l'ouverture d'une conversation | – |
| 3 | **Fiche d'aide** | `instructions.md` | ce que l'agent fait, ne fait pas, 3 exemples, lien du guide | 🧭 |
| 4 | **Skill d'aide** | `skills` de l'agent (`skill_aide.md`) | rien directement : c'est la méthode (sources, badges, format), chargée seulement quand il faut aider | – |
| 5 | **Guide utilisateur** | base `M14_guide_code` + outil `file_search` | comment bien poser sa question, limites, données personnelles | 📘 |
| 6 | **Exemples de questions** | Prompt Library de l'agent + outil MCP | 3 à 5 questions prêtes à copier | 💡 |
| 7 | **Support de la plateforme** | `sub_agents` → agent support | réponse sur l'usage du chat (conversations, fichiers…) tirée de la doc officielle | 🛟 |
| 8 | **Page web du guide** | page Builder publique | le guide complet, lisible sans compte (mail, intranet, QR code) | 🔗 |

Le partage des rôles :
- **L'aide métier**, propre à l'agent, est courte : fiche d'aide, starters, guide, exemples.
- **L'aide plateforme** est commune et écrite une seule fois : un agent support partagé.
- **La méthode** (comment aider, quels badges) est commune : le même skill peut être donné à tous les agents.

## Identifier l'origine de l'aide : les badges

Chaque bloc d'aide commence par le badge de **sa** source (`skill_aide.md`). La règle donnée au modèle :
**une source utilisée = son badge, jamais de badge sans la source**. Une réponse métier n'a pas de badge et se
termine par « Source : <document> ». La légende des badges est dans le guide (page web et base).

Le badge est **contrôlé par `tester.py`** : on compare les badges affichés aux outils réellement appelés
(`task.tool_calls`). 📘 doit venir de `guide_agent`, 💡 de `exemples__prompt_library`, 🛟 de
`delegate_support_prisme`. Un badge sans appel = badge menteur. Un appel sans badge = origine cachée.
C'est pour ça que le guide a **sa propre base** : un outil = une source, sans ambiguïté (un tag dans la base
métier marcherait aussi, mais le contrôle serait moins net).

## Code

| Fichier | Rôle |
|---|---|
| `guide.md` | le guide utilisateur : une seule source pour la base 📘 ET la page web 🔗 |
| `instructions.md` | le prompt de l'agent métier : son travail + la fiche d'aide 🧭 (`URL_GUIDE` remplacé par le script) |
| `skill_aide.md` | le skill `aide_novice` : sources, badges, format des blocs d'aide |
| `support.md` | le prompt de l'agent support de la plateforme |
| `exemples.yml` | les exemples de questions, publiés dans la Prompt Library de l'agent |
| `creer_bases.py` | bases `M14_rag_vdm_code` (M3/documents) et `M14_guide_code` (guide.md, remplacé à chaque lancement) |
| `creer_page.py` | page publique `M14_guide_demarches_code` (un bloc RichText markdown + css) |
| `creer_agents.py` | agent support (publié) puis agent métier : outils, starters, skill, sous-agent, exemples, publication |
| `tester.py` | 6 cas : aide, guide, exemples, support, question métier, utilisateur perdu ; contrôle des badges |

```bash
python M14/creer_bases.py      # ~1 min d'indexation
python M14/creer_page.py       # affiche l'URL de la page
python M14/creer_agents.py
python M14/tester.py           # Bilan : 6 / 6 cas OK (testé le 2026-12-10)
python M14/tester.py 4         # un seul cas
```

Après une modification : `guide.md` → `creer_bases.py` et `creer_page.py` ; un autre `.md` ou `exemples.yml` → `creer_agents.py`.

## Formats (vérifiés sur l'instance Alten, 2026-12-10)

```python
client.agents.update(agent_id,
    # suggestions : icon = emoji (ou nom d'icône), label = texte du bouton, prompt = message envoyé au clic
    starters=[{"icon": "❓", "label": "Comment m'utiliser ?", "prompt": "Aide : comment t'utiliser ?"}],
    # skill « inline » : le modèle voit name + description, et charge instructions par l'outil activate_skill
    skills=[{"name": "aide_novice", "description": "Active ce skill quand…", "instructions": "…"}],
    # sous-agent : vu par le modèle comme l'outil delegate_<name>
    sub_agents=[{"agent_id": support_id, "name": "support_prisme", "description": "…"}],
)
```

## Pièges

1. **`starters` accepte n'importe quoi** (liste de chaînes, autres clés) sans erreur. L'interface de chat n'affiche
   que `{icon, label, prompt}` : le format a été lu dans le code de l'interface, puis vérifié à l'écran.
2. **Le profil `simple` suffit** pour les skills et les sous-agents (testé). Pas besoin de `orchestrator`.
3. **Le sous-agent doit être publié.** Avec deux agents Haiku, la chaîne agent → support → documentation tient
   dans la limite de 30 s par appel. Avec des modèles plus lents, surveiller ce délai.
4. **Le badge est une consigne, pas une garantie** : le modèle pourrait l'oublier ou le mettre à tort. D'où le
   contrôle par `tester.py`, à relancer après chaque modification d'un prompt.
5. **Prompt Library** : lister, ne jamais chercher par `query` (ne trouve rien, voir M13). Les exemples sont
   rangés par agent et ne sont pas supprimés par `menage.py` (ils restent orphelins si l'agent est supprimé).
6. **Page markdown** : le css de base retire les puces des listes et laisse les titres sans style. On les remet
   dans le `css` du bloc (voir `creer_page.py`).
7. **Le support se limite à la documentation** (`prisme-docs`) : s'il ne trouve pas un bouton précis de l'écran,
   il le dit au lieu de l'inventer (cas 4 de `tester.py`). Pour une aide plus précise sur l'écran du chat,
   enrichir sa base avec une fiche maison.
8. Les conversations de `tester.py` apparaissent dans l'historique de l'utilisateur dont le jeton est dans `.env`.
