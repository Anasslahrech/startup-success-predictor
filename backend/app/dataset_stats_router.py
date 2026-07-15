"""
Endpoint d'analyse du dataset : expose des statistiques agrégées sur
backend/data/startups.csv pour la page d'exploration du frontend.

Robustesse : fonctionne quelle que soit la distribution des données
(n'importe quels secteurs, villes, fourchettes de budget) — aucune
valeur n'est hardcodée, tout est calculé dynamiquement depuis le CSV.
Les colonnes minimales attendues : budget, secteur, taille_equipe, ville, succes.
"""
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException

router = APIRouter()

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "startups.csv"

COLONNES_REQUISES = {"budget", "secteur", "taille_equipe", "ville", "succes"}


def _verifier_colonnes(df: pd.DataFrame) -> None:
    manquantes = COLONNES_REQUISES - set(df.columns)
    if manquantes:
        raise HTTPException(
            status_code=500,
            detail=f"Colonnes manquantes dans startups.csv : {sorted(manquantes)}. "
                   f"Colonnes disponibles : {sorted(df.columns.tolist())}",
        )


def _taux_succes_par_groupe(df: pd.DataFrame, colonne: str) -> list[dict]:
    """Calcule le taux de succès par valeur unique d'une colonne catégorielle.
    Robuste : fonctionne quelle que soit la liste des valeurs présentes."""
    grouped = (
        df.groupby(colonne, observed=True)["succes"]
        .agg(total="count", succes="sum")
        .reset_index()
    )
    grouped["taux_succes"] = (grouped["succes"] / grouped["total"]).round(3)
    return [
        {
            colonne: str(row[colonne]),
            "total": int(row["total"]),
            "succes": int(row["succes"]),
            "taux_succes": float(row["taux_succes"]),
        }
        for _, row in grouped.sort_values("total", ascending=False).iterrows()
    ]


def _tranches_budget_dynamiques(df: pd.DataFrame) -> list[dict]:
    """Génère les tranches de budget dynamiquement selon les valeurs réelles
    du dataset plutôt que des bornes hardcodées -- s'adapte à n'importe
    quelle distribution de budgets (micro-startups, scale-ups, etc.)."""
    budget_min = df["budget"].min()
    budget_max = df["budget"].max()

    # Calcule des bornes adaptées à la distribution réelle
    # (déciles : 25%, 50%, 75% + max pour 4 tranches équilibrées)
    q25 = df["budget"].quantile(0.25)
    q50 = df["budget"].quantile(0.50)
    q75 = df["budget"].quantile(0.75)

    # Évite les bornes identiques si les données sont très concentrées
    bornes = sorted(set([0, q25, q50, q75, budget_max * 1.01]))
    if len(bornes) < 3:
        # Fallback : 2 tranches si trop peu de variance
        bornes = [0, budget_max / 2, budget_max * 1.01]

    labels = []
    for i in range(len(bornes) - 1):
        lo = bornes[i]
        hi = bornes[i + 1]

        def fmt(v):
            if v >= 1_000_000:
                return f"{v / 1_000_000:.0f}M MAD"
            elif v >= 1_000:
                return f"{v / 1_000:.0f}K MAD"
            else:
                return f"{v:.0f} MAD"

        labels.append(f"{fmt(lo)} – {fmt(hi)}" if lo > 0 else f"< {fmt(hi)}")

    df = df.copy()
    df["budget_tranche"] = pd.cut(
        df["budget"],
        bins=bornes,
        labels=labels,
        include_lowest=True,
    )
    grouped = (
        df.groupby("budget_tranche", observed=True)["succes"]
        .agg(total="count", succes="sum")
        .reset_index()
    )
    grouped["taux_succes"] = (grouped["succes"] / grouped["total"]).round(3)
    return [
        {
            "tranche": str(row["budget_tranche"]),
            "total": int(row["total"]),
            "succes": int(row["succes"]),
            "taux_succes": float(row["taux_succes"]),
        }
        for _, row in grouped.iterrows()
        if row["total"] > 0
    ]


@router.get("/dataset-stats")
def dataset_stats():
    if not DATA_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail=f"Fichier dataset introuvable à {DATA_PATH}. "
                   f"Génère d'abord le dataset via build_dataset.py.",
        )

    df = pd.read_csv(DATA_PATH)
    _verifier_colonnes(df)

    # Supprime les lignes avec des valeurs manquantes sur les colonnes critiques
    df = df.dropna(subset=["budget", "secteur", "ville", "succes"])
    df["succes"] = df["succes"].astype(int)

    return {
        "taille_dataset": len(df),
        "taux_succes_global": round(float(df["succes"].mean()), 3),
        "colonnes_disponibles": df.columns.tolist(),
        "par_secteur": _taux_succes_par_groupe(df, "secteur"),
        "par_ville": _taux_succes_par_groupe(df, "ville"),
        "par_budget": _tranches_budget_dynamiques(df),
        "stats_budget": {
            "min": int(df["budget"].min()),
            "max": int(df["budget"].max()),
            "mediane": int(df["budget"].median()),
            "moyenne": int(df["budget"].mean()),
        },
        "stats_equipe": {
            "min": int(df["taille_equipe"].min()),
            "max": int(df["taille_equipe"].max()),
            "mediane": int(df["taille_equipe"].median()),
        },
    }