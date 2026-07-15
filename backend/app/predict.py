"""
Router FastAPI pour l'endpoint de prédiction /api/predict.
"""
from typing import List

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException

from app.model_loader import get_encoders, get_model
from app.prediction_logger import log_prediction
from app.schemas import PredictionInput, PredictionOutput, ShapContribution

router = APIRouter()

# Plages d'entraînement pour détecter les entrées hors distribution
TRAIN_RANGES = {
    "budget":        (1_000,   50_000_000),
    "taille_equipe": (1,       200),
    "valorisation":  (0,       5),
}


def _extract_pitch_features(pitch: str | None) -> dict:
    """Reproduit nlp_features.extract_nlp_features sans dépendre du module scripts/."""
    if not pitch or pitch.strip() == "":
        return {"pitch_longueur": 0, "pitch_score_traction": 0.0, "pitch_sentiment": 0.0}

    text = pitch.strip()
    longueur = len(text)

    mots_traction = [
        "croissance", "clients", "revenus", "traction", "utilisateurs",
        "partenariat", "levée", "investissement", "mrr", "arr", "b2b", "b2c",
        "scale", "expansion", "marché", "part", "chiffre", "affaires",
    ]
    score_traction = sum(1 for m in mots_traction if m in text.lower()) / len(mots_traction)

    mots_positifs = [
        "innovant", "unique", "leader", "fort", "croissance", "succès",
        "opportunité", "solution", "impact", "disruption", "performant",
    ]
    mots_negatifs = [
        "problème", "difficulté", "risque", "échec", "perte", "dette",
    ]
    pos = sum(1 for m in mots_positifs if m in text.lower())
    neg = sum(1 for m in mots_negatifs if m in text.lower())
    sentiment = (pos - neg) / max(pos + neg, 1) if (pos + neg) > 0 else 0.0

    return {
        "pitch_longueur":      longueur,
        "pitch_score_traction": round(score_traction, 4),
        "pitch_sentiment":     round(sentiment, 4),
    }


def _encode_input(inp: PredictionInput) -> pd.DataFrame:
    """Construit le DataFrame feature attendu par le modèle (label encoding)."""
    encoders = get_encoders()

    try:
        secteur_enc = int(encoders["secteur"].transform([inp.secteur])[0])
    except Exception:
        secteur_enc = 0

    try:
        ville_enc = int(encoders["ville"].transform([inp.ville])[0])
    except Exception:
        ville_enc = 0

    pitch_feats = _extract_pitch_features(inp.pitch)

    return pd.DataFrame([{
        "budget":               inp.budget,
        "secteur":              secteur_enc,
        "taille_equipe":        inp.taille_equipe,
        "ville":                ville_enc,
        "pitch_longueur":       pitch_feats["pitch_longueur"],
        "pitch_score_traction": pitch_feats["pitch_score_traction"],
        "pitch_sentiment":      pitch_feats["pitch_sentiment"],
    }])


def _check_distribution(inp: PredictionInput) -> List[str]:
    warnings = []
    for field, (lo, hi) in TRAIN_RANGES.items():
        val = getattr(inp, field)
        if not (lo <= val <= hi):
            warnings.append(
                f"'{field}' ({val}) est hors de la plage d'entraînement [{lo}, {hi}]."
            )
    return warnings


@router.post("/predict", response_model=PredictionOutput)
def predict(inp: PredictionInput) -> PredictionOutput:
    model = get_model()
    X = _encode_input(inp)

    try:
        proba = float(model.predict_proba(X)[0][1])
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erreur modèle : {exc}") from exc

    # SHAP values (optionnel)
    shap_contribs: List[ShapContribution] = []
    try:
        import shap
        explainer = shap.TreeExplainer(model)
        shap_vals = explainer.shap_values(X)
        sv = shap_vals[1][0] if isinstance(shap_vals, list) else shap_vals[0]
        for feat, val, imp in zip(X.columns, X.values[0], sv):
            shap_contribs.append(ShapContribution(feature=feat, value=float(val), impact=float(imp)))
        shap_contribs.sort(key=lambda x: abs(x.impact), reverse=True)
        shap_contribs = shap_contribs[:10]
    except Exception:
        pass

    avertissements = _check_distribution(inp)
    hors_dist    = len(avertissements) > 0
    pitch_fourni = inp.pitch is not None and inp.pitch.strip() != ""

    encoders = get_encoders()
    taille_echantillon = int(encoders.get("taille_echantillon", 133)) if isinstance(encoders, dict) else 133

    log_prediction(
        secteur            = inp.secteur,
        ville              = inp.ville,
        budget             = inp.budget,
        taille_equipe      = inp.taille_equipe,
        probabilite_succes = proba,
        hors_distribution  = hors_dist,
        pitch_fourni       = pitch_fourni,
    )

    return PredictionOutput(
        probabilite_succes          = round(proba, 4),
        shap_values                 = shap_contribs,
        taille_echantillon          = taille_echantillon,
        avertissements_distribution = avertissements,
    )
