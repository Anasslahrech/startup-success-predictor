"""
Entraînement du modèle de prédiction de succès des startups marocaines.

Entrée : backend/data/startups.csv
Features : budget, secteur, taille_equipe, ville + 3 features NLP pitch
Sortie : backend/models/model.pkl + backend/models/encoders.pkl
"""
from pathlib import Path
import sys

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.preprocessing import LabelEncoder

sys.path.append(str(Path(__file__).resolve().parent))
from nlp_features import extract_nlp_features

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "startups.csv"
MODELS_DIR = Path(__file__).resolve().parent.parent / "models"


def main():
    df = pd.read_csv(DATA_PATH)

    nlp_feats = df["pitch"].fillna("").apply(extract_nlp_features).apply(pd.Series)
    df = pd.concat([df, nlp_feats], axis=1)

    encoders = {
        "secteur": LabelEncoder().fit(df["secteur"]),
        "ville": LabelEncoder().fit(df["ville"]),
    }

    X = pd.DataFrame({
        "budget": df["budget"],
        "secteur": encoders["secteur"].transform(df["secteur"]),
        "taille_equipe": df["taille_equipe"],
        "ville": encoders["ville"].transform(df["ville"]),
        "pitch_longueur": df["pitch_longueur"],
        "pitch_score_traction": df["pitch_score_traction"],
        "pitch_sentiment": df["pitch_sentiment"],
    })
    y = df["succes"]

    model = RandomForestClassifier(
        n_estimators=300, max_depth=6, random_state=42, class_weight="balanced"
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(model, X, y, cv=cv, scoring="roc_auc")
    print(f"ROC-AUC (5-fold CV) : {scores.mean():.3f} ± {scores.std():.3f}")

    scores_sans_nlp = cross_val_score(
        model, X.drop(columns=["pitch_longueur", "pitch_score_traction", "pitch_sentiment"]),
        y, cv=cv, scoring="roc_auc"
    )
    print(f"ROC-AUC sans NLP    : {scores_sans_nlp.mean():.3f} ± {scores_sans_nlp.std():.3f}")

    model.fit(X, y)

    MODELS_DIR.mkdir(exist_ok=True)
    joblib.dump(model, MODELS_DIR / "model.pkl")
    joblib.dump(encoders, MODELS_DIR / "encoders.pkl")
    print(f"Modèle sauvegardé dans {MODELS_DIR}")


if __name__ == "__main__":
    main()