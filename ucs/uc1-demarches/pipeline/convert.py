"""Étape 1 du RAG (M13) : convertir les documents d'origine en Markdown propre.

- rag/sources.yml    : registre des documents ; un fichier de raw/ absent du registre, ou dont
                       l'empreinte sha256 a changé, est REFUSÉ (version non tracée)
- rag/rag.yml        : dossiers et règles de nettoyage
- rag/data_model.yml : le doc_type du nom de fichier doit y exister ; les types « indexation: exclu »
                       (registres nominatifs : liste électorale, état civil…) ne sont PAS convertis (RGPD)
- rag/raw/           : documents d'origine, nommés <doc_type>__<sujet>__v<version>__<date_effet>.<ext>
- rag/build/md/      : un .md par document, avec un en-tête YAML (titre, type, version, date d'effet,
                       source_uri = URL d'origine, citée à l'usager)

Nettoyage :
- HTML : seul le contenu principal est gardé (sans menu, pied de page, bandeau cookies) ;
- PDF  : « Article N – … », « 3.1 … », questions numérotées et lignes en MAJUSCULES deviennent des titres ;
- liens et images retirés (le texte du lien est gardé), titres vides supprimés ;
- sommaires, numéros de page, en-têtes / pieds de page répétés, lignes vides multiples ;
- grands tableaux transformés en une phrase par ligne.

    python ucs/uc1-demarches/pipeline/convert.py              # tous les documents de raw/
    python ucs/uc1-demarches/pipeline/convert.py <fichier>    # un seul document
"""
import hashlib
import io
import re
import sys
from collections import Counter
from pathlib import Path

import yaml
from bs4 import BeautifulSoup
from markitdown import MarkItDown

from commun import SOURCES, TYPES, chemin, conf, rel

RAW = chemin("raw")
MD = chemin("md")
REPETITION_MAX = conf["conversion"]["repetition_max"]
TABLEAU_MAX = conf["conversion"]["tableau_max_lignes"]

NOM = re.compile(r"^(?P<doc_type>[a-z0-9_]+)__(?P<sujet>[a-z0-9-]+)__v(?P<version>[\w.]+)__(?P<date>\d{4}-\d{2}-\d{2})$")
SOMMAIRE = re.compile(r"\.{4,}\s*\d+\s*$")                       # « 2.1 Format ........ 10 »
NUM_PAGE = re.compile(r"^\s*(page\s*)?\d+(\s*(/|sur)\s*\d+)?\s*$", re.I)
TITRE_SOMMAIRE = re.compile(r"^\s*(#+\s*)?(sommaire|table des mati[eè]res)\s*$", re.I)
TITRE_GENERIQUE = re.compile(r"^\s*#+\s*(bienvenue|accueil|menu)\s*$", re.I)
HORS_CONTENU = re.compile(r"footer|cookie|modal|tarteaucitron|breadcrumb|skip", re.I)  # id / class à retirer


def verifier_registre(fichiers: list[Path]) -> None:
    """Chaque fichier converti doit être dans sources.yml, avec la même empreinte."""
    erreurs = []
    for f in fichiers:
        src = SOURCES.get(f.name)
        if src is None:
            erreurs.append(f"{f.name} : absent de sources.yml")
        elif hashlib.sha256(f.read_bytes()).hexdigest() != src["sha256"]:
            erreurs.append(f"{f.name} : sha256 différent de sources.yml (document modifié ?)")
    manquants = sorted(set(SOURCES) - {p.name for p in RAW.iterdir()})
    erreurs += [f"{m} : listé dans sources.yml mais absent de raw/" for m in manquants]
    if erreurs:
        sys.exit("Registre des sources incohérent :\n  " + "\n  ".join(erreurs))


def infos_du_nom(fichier: Path) -> dict:
    """Lit type, sujet, version et date d'effet dans le nom du fichier."""
    m = NOM.match(fichier.stem)
    if not m:
        sys.exit(f"Nom non conforme : {fichier.name}\n"
                 "Attendu : <doc_type>__<sujet>__v<version>__<date_effet>.<ext>")
    infos = m.groupdict()
    if infos["doc_type"] not in TYPES:
        sys.exit(f"{fichier.name} : doc_type « {infos['doc_type']} » absent de data_model.yml")
    return infos


def est_structure(ligne: str) -> bool:
    """Titres, tableaux et listes ne sont jamais considérés comme des en-têtes répétés."""
    return ligne.lstrip().startswith(("#", "|", "-", "*", ">")) or re.match(r"^\s*\d+[.)]\s", ligne) is not None


def tableau_en_phrases(lignes: list[str]) -> list[str]:
    """| Pièce | Original | Copie |  →  « Pièce : Passeport ; Original : oui ; Copie : non. »"""
    cellules = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lignes]
    entete, corps = cellules[0], [c for c in cellules[2:] if any(c)]  # ligne 2 = |---|---|
    return ["- " + " ; ".join(f"{e} : {v}" for e, v in zip(entete, c) if v) + "." for c in corps] + [""]


def contenu_html(fichier: Path) -> io.BytesIO:
    """Garde le contenu principal d'une page web : <main> ou <article>, sinon <body> sans l'habillage."""
    page = BeautifulSoup(fichier.read_bytes(), "html.parser")
    for el in page.find_all(["script", "style", "noscript", "nav", "header", "footer", "aside"]):
        el.decompose()
    for el in page.find_all(lambda e: e.attrs is not None and HORS_CONTENU.search(f"{e.get('id', '')} {' '.join(e.get('class', []))}")):
        el.decompose()
    zone = page.find("main") or page.find(attrs={"role": "main"}) or page.find("article") or page.body or page
    return io.BytesIO(str(zone).encode())


def titres_pdf(texte: str) -> str:
    """Un PDF converti n'a pas de titres Markdown : on les reconnaît à leur forme."""
    lignes, sortie, i = texte.splitlines(), [], 0
    while i < len(lignes):
        l = lignes[i].strip()
        if re.match(r"^Article\s+\d+\b", l):                                   # Article 3 – Bénéficiaires
            sortie.append(f"## {l}")
        elif re.match(r"^\d+\.\d+\.?\s+\S", l) and len(l) < 100 and not l.endswith((".", ";", ",")):
            sortie.append(f"### {l}")                                            # 3.1 Les Pauses Fraîcheur…
        elif re.match(r"^\d{1,2}\.\s+\S", l):                                    # 1. Comment puis-je … ?
            question, j = l, i
            while not question.endswith("?") and j + 1 < len(lignes) and lignes[j + 1].strip() and j - i < 2:
                j += 1
                question += " " + lignes[j].strip()
            if question.endswith("?"):
                sortie.append(f"## {question}")
                i = j
            else:
                sortie.append(lignes[i])
        elif 6 <= len(l) <= 80 and l == l.upper() and re.search(r"[A-ZÀ-Ý]{3}", l) and not l.startswith(("•", "-")):
            sortie.append(f"## {l}")                                             # FORMULAIRE
        else:
            sortie.append(lignes[i])
        i += 1
    return "\n".join(sortie)


def nettoyer(texte: str) -> str:
    texte = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", texte)          # images
    texte = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", texte)       # [texte](url) → texte
    texte = re.sub(r"</?u>", "", texte)                             # soulignés HTML
    lignes = texte.replace("\f", "\n").splitlines()
    lignes = [l for l in lignes if not re.match(r"^\s*#+\s*$", l)]  # titres vides
    lignes = [l for l in lignes if not TITRE_GENERIQUE.match(l)]
    # ligne entièrement en gras = sous-titre (pages web sans balises <h2>/<h3>)
    lignes = [re.sub(r"^\*\*([^*]{6,100}?)\*\*\s*:?\s*$", r"### \1", l.strip()) if l.startswith("**") else l
              for l in lignes]

    # 1. sommaire et numéros de page
    lignes = [l for l in lignes if not (SOMMAIRE.search(l) or NUM_PAGE.match(l) or TITRE_SOMMAIRE.match(l))]

    # 2. en-têtes / pieds de page : lignes courtes répétées
    compte = Counter(l.strip() for l in lignes if l.strip() and not est_structure(l) and len(l) < 80)
    repetees = {l for l, n in compte.items() if n > REPETITION_MAX}
    lignes = [l for l in lignes if l.strip() not in repetees]

    # 3. grands tableaux → une phrase par ligne
    sortie, tableau = [], []
    for l in lignes + [""]:
        if l.lstrip().startswith("|"):
            tableau.append(l)
            continue
        if tableau:
            sortie += tableau_en_phrases(tableau) if len(tableau) - 2 > TABLEAU_MAX else tableau
            tableau = []
        sortie.append(l.rstrip())

    # 4. lignes vides multiples
    return re.sub(r"\n{3,}", "\n\n", "\n".join(sortie)).strip() + "\n"


def convertir(fichier: Path, md: MarkItDown) -> Path | None:
    infos = infos_du_nom(fichier)
    if TYPES[infos["doc_type"]].get("defaut", {}).get("indexation") == "exclu":
        return None  # registre nominatif : jamais dans le RAG
    if fichier.suffix.lower() in (".html", ".htm", ".xhtml"):
        brut = md.convert_stream(contenu_html(fichier), file_extension=".html").text_content
    else:
        brut = md.convert(str(fichier)).text_content
    if fichier.suffix.lower() == ".pdf":
        brut = titres_pdf(brut)
    texte = nettoyer(brut)

    # titre = premier titre du document, quel que soit son niveau (promu en H1)
    lignes = texte.splitlines()
    k = next((k for k, l in enumerate(lignes) if l.startswith("#")), None)
    if k is None:  # aucun titre : on en crée un à partir du sujet
        titre = infos["sujet"].replace("-", " ").capitalize()
        texte = f"# {titre}\n\n{texte}"
    else:
        titre = lignes[k].lstrip("#").strip()
        if not lignes[k].startswith("# "):
            lignes[k] = f"# {titre}"
            texte = "\n".join(lignes) + "\n"

    entete = {
        "doc_id": fichier.stem,
        "doc_title": titre,
        "doc_type": infos["doc_type"],
        "doc_version": infos["version"],
        "date_effet": infos["date"],
        "source_uri": SOURCES[fichier.name].get("url") or SOURCES[fichier.name]["publie_sur"],
        "source_fichier": fichier.name,
    }
    cible = MD / f"{fichier.stem}.md"
    cible.write_text("---\n" + yaml.safe_dump(entete, allow_unicode=True, sort_keys=False) + "---\n" + texte)
    return cible


fichiers = [Path(sys.argv[1]).resolve()] if len(sys.argv) > 1 else sorted(p for p in RAW.iterdir() if p.is_file())
if not fichiers:
    sys.exit(f"Aucun document dans {RAW}")
verifier_registre(fichiers)
MD.mkdir(parents=True, exist_ok=True)

md = MarkItDown()
for f in fichiers:
    cible = convertir(f, md)
    if cible is None:
        print(f"{f.name:70} ✗ exclu (registre nominatif, indexation: exclu)")
        continue
    n = len(cible.read_text().split())
    print(f"{f.name:70} → {rel(cible)}  ({n} mots)")
