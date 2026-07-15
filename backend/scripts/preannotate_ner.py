"""
Pré-annotation NER par règles sur les pitchs scrapés (backend/data/startups.csv).

Génère un fichier JSON au format spaCy training data :
    [(texte, {"entities": [(start, end, label), ...]}), ...]

Entités ciblées : ORG (nom startup), SECTEUR_MENTION, TECH, LIEU.

IMPORTANT : ce sont des annotations PAR RÈGLES, donc imparfaites par
construction (faux positifs/négatifs attendus). Elles servent de point de
départ pour accélérer l'annotation manuelle -- chaque ligne doit être
relue et corrigée à la main avant l'entraînement final. Ne pas entraîner
directement sur cette sortie sans relecture, sous peine d'apprendre les
erreurs systématiques des règles plutôt que de vraies entités.

Usage :
    python preannotate_ner.py
    -> écrit ner_preannotations.json (à corriger)
    -> écrit ner_preannotations_review.html (pour relecture visuelle rapide)
"""
import json
import re
from pathlib import Path

import pandas as pd

DATA_PATH = Path("../data/startups.csv")
OUTPUT_JSON = Path("ner_preannotations.json")
OUTPUT_HTML = Path("ner_preannotations_review.html")

# Textes à exclure : contenu générique du site plutôt qu'un vrai pitch
# (repéré lors de l'échantillonnage -- ex: Dotma qui ne décrit pas
# l'activité mais renvoie au menu du site).
PATTERNS_EXCLUSION = [
    re.compile(r"son secteur d'activit\u00e9.{0,30}coeur de m\u00e9tier", re.I),
    re.compile(r"guide des startups au maroc", re.I),
]

# Mots-clés secteur : variantes textuelles observées dans les pitchs
# (différentes du champ structuré "secteur" du CSV, qui est normalisé).
MOTS_SECTEUR = [
    "fintech", "cleantech", "greentech", "proptech", "edtech", "healthtech",
    "biotech", "medtech", "adtech", "martech", "retailtech", "agritech",
    "foodtech", "legaltech", "sportech", "traveltech", "spacetech",
    "mobiltech", "worktech", "e-commerce", "mediatech",
]

# Mots-clés technologie : termes techniques génériques mentionnés dans les
# pitchs, indépendants du secteur d'activité.
MOTS_TECH = [
    "intelligence artificielle", "ia agentique", r"\bia\b", "blockchain",
    "saas", "api", "machine learning", "cloud", "iot",
    "application mobile", "plateforme mobile", "algorithme",
    "analyse pr\u00e9dictive", "donn\u00e9es",
]

# Villes marocaines + quelques villes étrangères fréquentes vues dans le
# scraping (Paris, San Francisco...), pour capter les mentions explicites
# de lieu dans le texte du pitch lui-même (pas la colonne "ville" du CSV).
#
# Pour "maroc", on utilise un pattern qui capte le mot complet (marocain,
# marocaine, marocaines, Maroc) plutôt que la racine seule -- sinon
# re.finditer("maroc", ...) matche bien "marocaine" mais ne renvoie que les
# 5 premiers caractères ("maroc"), tronquant l'entité au milieu du mot.
MOTS_LIEU = [
    r"maroc(?:aine?s?)?", "casablanca", "rabat", "tanger", "marrakech",
    "f\u00e8s", "agadir", "t\u00e9mara", "paris", "san francisco",
    r"africain(?:es?)?", "afrique australe", "afrique du nord", "afrique",
]


def trouver_occurrences(text: str, mots: list[str], label: str) -> list[tuple]:
    """Trouve toutes les occurrences (insensibles à la casse) des mots-clés
    donnés dans le texte, renvoie une liste de tuples (start, end, label)."""
    spans = []
    text_lower = text.lower()
    for mot in mots:
        for m in re.finditer(mot, text_lower):
            spans.append((m.start(), m.end(), label))
    return spans


def deviner_org(text: str, nom_connu: str) -> tuple | None:
    """Cherche le nom connu de la startup (colonne 'nom' du CSV) dans le
    texte du pitch -- c'est la source la plus fiable, plutôt que deviner
    par position dans la phrase."""
    if not isinstance(nom_connu, str) or not nom_connu.strip():
        return None
    idx = text.lower().find(nom_connu.lower())
    if idx == -1:
        return None
    return (idx, idx + len(nom_connu), "ORG")


def supprimer_chevauchements(spans: list[tuple]) -> list[tuple]:
    """spaCy n'accepte pas d'entités qui se chevauchent -- on garde la plus
    longue en cas de conflit, triée par position de départ."""
    spans_triees = sorted(spans, key=lambda s: (s[0], -(s[1] - s[0])))
    resultat = []
    derniere_fin = -1
    for start, end, label in spans_triees:
        if start >= derniere_fin:
            resultat.append((start, end, label))
            derniere_fin = end
    return resultat


def est_exclu(text: str) -> bool:
    return any(p.search(text) for p in PATTERNS_EXCLUSION)


def main():
    df = pd.read_csv(DATA_PATH)
    df = df[df["pitch"].notna() & (df["pitch"].str.len() > 20)]

    resultats = []
    exclus = 0

    for _, r in df.iterrows():
        text = r["pitch"]

        if est_exclu(text):
            exclus += 1
            continue

        spans = []

        org_span = deviner_org(text, r["nom"])
        if org_span:
            spans.append(org_span)

        spans += trouver_occurrences(text, MOTS_SECTEUR, "SECTEUR_MENTION")
        spans += trouver_occurrences(text, MOTS_TECH, "TECH")
        spans += trouver_occurrences(text, MOTS_LIEU, "LIEU")

        spans = supprimer_chevauchements(spans)

        resultats.append({
            "nom": r["nom"],
            "text": text,
            "entities": spans,
        })

    with OUTPUT_JSON.open("w", encoding="utf-8") as f:
        json.dump(resultats, f, ensure_ascii=False, indent=2)

    # Page HTML de relecture rapide : surlignage coloré par entité, pour
    # repérer visuellement les erreurs de pré-annotation avant correction.
    couleurs = {
        "ORG": "#fde68a", "SECTEUR_MENTION": "#bfdbfe",
        "TECH": "#bbf7d0", "LIEU": "#fbcfe8",
    }
    html_parts = [
        "<html><head><meta charset='utf-8'><style>",
        "body{font-family:sans-serif;max-width:900px;margin:2rem auto;line-height:1.8}",
        ".item{margin-bottom:1.5rem;padding:1rem;border:1px solid #ddd;border-radius:8px}",
        ".nom{font-weight:bold;color:#555;font-size:0.85rem;margin-bottom:0.3rem}",
        "mark{padding:0 3px;border-radius:3px}",
        "</style></head><body>",
        "<h2>Relecture des pré-annotations NER (à corriger à la main)</h2>",
        "<p>Légende : ",
    ]
    for label, color in couleurs.items():
        html_parts.append(f"<span style='background:{color};padding:2px 6px;border-radius:3px;margin-right:6px'>{label}</span>")
    html_parts.append("</p>")

    for item in resultats:
        text = item["text"]
        spans = sorted(item["entities"], key=lambda s: s[0])
        pieces = []
        cursor = 0
        for start, end, label in spans:
            pieces.append(text[cursor:start])
            color = couleurs.get(label, "#eee")
            pieces.append(f"<mark style='background:{color}' title='{label}'>{text[start:end]}</mark>")
            cursor = end
        pieces.append(text[cursor:])
        html_parts.append(
            f"<div class='item'><div class='nom'>{item['nom']}</div><div>{''.join(pieces)}</div></div>"
        )

    html_parts.append("</body></html>")
    OUTPUT_HTML.write_text("\n".join(html_parts), encoding="utf-8")

    print(f"Pitchs trait\u00e9s    : {len(resultats)}")
    print(f"Pitchs exclus     : {exclus} (contenu g\u00e9n\u00e9rique)")
    print(f"Entit\u00e9s totales  : {sum(len(r['entities']) for r in resultats)}")

    par_label = {}
    for r in resultats:
        for _, _, label in r["entities"]:
            par_label[label] = par_label.get(label, 0) + 1
    print("R\u00e9partition par label :", par_label)
    print(f"\nFichiers \u00e9crits :")
    print(f"  - {OUTPUT_JSON.resolve()} (donn\u00e9es \u00e0 corriger)")
    print(f"  - {OUTPUT_HTML.resolve()} (ouvre-le dans un navigateur pour relire visuellement)")


if __name__ == "__main__":
    main()