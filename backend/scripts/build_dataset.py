"""
Construit backend/data/startups.csv (dataset d'entraînement) à partir de
backend/scripts/startupma_raw.csv (sortie brute du scraper start-up.ma).

Règles de construction :
- budget         : point milieu de la fourchette "Chiffre d'affaires"
- taille_equipe  : point milieu de la fourchette "Effectif"
- valorisation   : rang ordinal 0-5 basé sur "Valorisation estimée"
                   (feature réelle scrapée, forte corrélation avec succès)
- secteur        : normalisation des 13 catégories scrapées (snake_case)
- ville          : une des 6 grandes villes marocaines, sinon "autre"
- succes (0/1)   : 1 uniquement si "En activité" ET créée il y a >= 2 ans
                   (survie prouvée). Tout le reste -> 0.
"""
import re
from pathlib import Path

import pandas as pd

CURRENT_YEAR = 2026

RAW_CSV = Path("startupma_raw.csv")
OUTPUT_CSV = Path("../data/startups.csv")

VILLES_VALIDES = {"casablanca", "rabat", "tanger", "marrakech", "fes", "agadir"}

SECTEUR_MAP = {
    "adtech – martech": "adtech_martech",
    "cleantech – greentech": "cleantech_greentech",
    "entertainment – mediatech": "entertainment_mediatech",
    "fintech – assurtech": "fintech_assurtech",
    "foodtech – agritech": "foodtech_agritech",
    "healthtech – biotech – medtech": "healthtech_biotech_medtech",
    "hr – worktech – edtech": "hr_worktech_edtech",
    "legaltech": "legaltech",
    "mobility – logistics – proptech": "mobility_logistics_proptech",
    "retailtech – e-commerce": "retailtech_e_commerce",
    "sportech": "sportech",
    "telecom – iot – cloud": "telecom_iot_cloud",
    "traveltech – spacetech": "traveltech_spacetech",
    "security – privacy": None,
}

CA_MAP = [
    (re.compile(r"moins de 1 million", re.I), 500_000),
    (re.compile(r"1 à 5 millions", re.I), 3_000_000),
    (re.compile(r"5 à 10 millions", re.I), 7_500_000),
    (re.compile(r"10 à 20 millions", re.I), 15_000_000),
    (re.compile(r"20 à 50 millions", re.I), 35_000_000),
    (re.compile(r"50 à 100 millions", re.I), 75_000_000),
    (re.compile(r"100 à 200 millions", re.I), 150_000_000),
    (re.compile(r"200 à 500 millions", re.I), 350_000_000),
]

EFFECTIF_MAP = [
    (re.compile(r"0-1\s*employ", re.I), 1),
    (re.compile(r"2-10\s*employ", re.I), 6),
    (re.compile(r"11-50\s*employ", re.I), 30),
    (re.compile(r"51-200\s*employ", re.I), 125),
    (re.compile(r"201-500\s*employ", re.I), 350),
    (re.compile(r"501-1\.?000\s*employ", re.I), 750),
    (re.compile(r"1\.?001-5\.?000\s*employ", re.I), 3000),
]

# Rang ordinal 0-5 basé sur la valorisation estimée scrapée.
# Représentation ordinale plutôt que valeur MAD pour éviter les fausses
# distances métriques (passage de 0→1 MDH vs 50→100 MDH ont des
# significations très différentes pour une startup early-stage).
VALORISATION_RANG = {
    "Moins de 1 MDH":   0,
    "1 MDH - 10 MDH":   1,
    "10 MDH - 25 MDH":  2,
    "25 MDH - 50 MDH":  3,
    "50 MDH - 100 MDH": 4,
    "100 MDH - 200 MDH": 5,
}


def map_budget(ca_text: str) -> float | None:
    if not isinstance(ca_text, str) or not ca_text.strip():
        return None
    for pattern, value in CA_MAP:
        if pattern.search(ca_text):
            return value
    return None


def map_taille_equipe(effectif_text: str) -> int | None:
    if not isinstance(effectif_text, str) or not effectif_text.strip():
        return None
    for pattern, value in EFFECTIF_MAP:
        if pattern.search(effectif_text):
            return value
    return None


def map_valorisation(val_text: str) -> int | None:
    """Renvoie le rang ordinal 0-5 ou None si non mappable."""
    if not isinstance(val_text, str) or not val_text.strip():
        return None
    return VALORISATION_RANG.get(val_text.strip())


def map_secteur(secteur_text: str) -> str | None:
    if not isinstance(secteur_text, str) or not secteur_text.strip():
        return None
    return SECTEUR_MAP.get(secteur_text.strip().lower())


def map_ville(ville_text: str) -> str:
    if not isinstance(ville_text, str) or not ville_text.strip():
        return "autre"
    for c in [v.strip().lower() for v in ville_text.split(",")]:
        c_clean = c.replace("privé : ", "").strip()
        if c_clean in VILLES_VALIDES:
            return c_clean
    return "autre"


def map_succes(etat: str, creation_year) -> int | None:
    if not isinstance(etat, str):
        return None
    if etat.strip().lower() != "en activité":
        return 0
    if pd.isna(creation_year) or creation_year == "":
        return None
    try:
        age = CURRENT_YEAR - int(float(creation_year))
        return 1 if age >= 2 else 0
    except (ValueError, TypeError):
        return None


def main():
    df_raw = pd.read_csv(RAW_CSV)
    print(f"Lignes brutes chargées : {len(df_raw)}")

    rows = []
    skipped = {"secteur": 0, "budget": 0, "effectif": 0,
               "succes_indetermine": 0, "valorisation": 0}

    for _, r in df_raw.iterrows():
        budget = map_budget(r.get("Chiffre d'affaires"))
        taille_equipe = map_taille_equipe(r.get("Effectif"))
        valorisation = map_valorisation(r.get("Valorisation estimée"))
        secteur = map_secteur(r.get("secteur"))
        ville = map_ville(r.get("Ville"))
        succes = map_succes(r.get("État de la Start-up"), r.get("Création"))

        if secteur is None:
            skipped["secteur"] += 1
            continue
        if budget is None:
            skipped["budget"] += 1
            continue
        if taille_equipe is None:
            skipped["effectif"] += 1
            continue
        if succes is None:
            skipped["succes_indetermine"] += 1
            continue
        if valorisation is None:
            # On ne rejette pas la ligne : on met le rang 0 par défaut
            # (conservatif) et on note l'imputation
            valorisation = 0
            skipped["valorisation"] += 1

        rows.append({
            "nom": r.get("nom"),
            "url": r.get("url"),
            "pitch": r.get("pitch", ""),
            "budget": budget,
            "secteur": secteur,
            "taille_equipe": taille_equipe,
            "valorisation": valorisation,
            "ville": ville,
            "succes": succes,
        })

    df_out = pd.DataFrame(rows)

    print(f"Lignes conservées      : {len(df_out)}")
    print(f"Lignes exclues          : {sum(skipped.values())} -> détail : {skipped}")
    print()
    print("Répartition succes :")
    print(df_out["succes"].value_counts())
    print()
    print("Répartition valorisation (rang 0-5) :")
    print(df_out["valorisation"].value_counts().sort_index())

    OUTPUT_CSV.parent.mkdir(exist_ok=True)
    df_out.to_csv(OUTPUT_CSV, index=False)
    print(f"\nSauvegardé -> {OUTPUT_CSV.resolve()}")


if __name__ == "__main__":
    main()