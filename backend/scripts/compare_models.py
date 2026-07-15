"""
Compare plusieurs modèles de classification sur le dataset réel des
startups marocaines, pour justifier le choix final dans le rapport.

Modèles comparés :
- RandomForest        (modèle actuellement utilisé en production)
- XGBoost              (gradient boosting, souvent performant sur petits jeux
                        tabulaires)
- Régression logistique (baseline linéaire, interprétable, sert de référence
                        pour juger si la complexité des modèles d'ensemble
                        est justifiée)

Sortie : tableau ROC-AUC (moyenne ± écart-type, 5-fold CV stratifié) pour
chaque modèle, avec et sans features NLP -> à coller dans le rapport.
"""
from pathlib import Path
import sys

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from xgboost import XGBClassifier

sys.path.append(str(Path(__file__).resolve().parent))
from nlp_features import extract_nlp_features  # noqa: E402

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "startups.csv"

NLP_COLS = ["pitch_longueur", "pitch_score_traction", "pitch_sentiment"]
BASE_COLS = ["budget", "secteur", "taille_equipe", "ville"]


def load_features():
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
    return X, y


def get_models():
    """Régression logistique mise dans un Pipeline avec StandardScaler car
    contrairement aux modèles d'arbres, elle est sensible à l'échelle des
    features (budget en millions vs sentiment entre -1 et 1)."""
    return {
        "RandomForest": RandomForestClassifier(
            n_estimators=300, max_depth=6, random_state=42, class_weight="balanced"
        ),
        "XGBoost": XGBClassifier(
            n_estimators=300, max_depth=4, learning_rate=0.05,
            random_state=42, eval_metric="logloss",
            scale_pos_weight=1.0,  # ajusté ci-dessous si besoin selon le déséquilibre
        ),
        "RegressionLogistique": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(
                max_iter=1000, class_weight="balanced", random_state=42
            )),
        ]),
    }


def run_comparison(X, y, cv, label):
    print(f"\n--- {label} ---")
    results = {}
    for name, model in get_models().items():
        scores = cross_val_score(model, X, y, cv=cv, scoring="roc_auc")
        results[name] = (scores.mean(), scores.std())
        print(f"{name:25s} ROC-AUC : {scores.mean():.3f} \u00b1 {scores.std():.3f}")
    return results


def main():
    X, y = load_features()
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    print(f"Taille du dataset : {len(X)} lignes "
          f"({y.sum()} succ\u00e8s / {len(y) - y.sum()} non-succ\u00e8s)")

    results_full = run_comparison(X, y, cv, "Avec features NLP (7 features)")
    results_base = run_comparison(X[BASE_COLS], y, cv, "Sans features NLP (4 features)")

    print("\n=== Tableau r\u00e9capitulatif (\u00e0 coller dans le rapport) ===")
    print(f"{'Mod\u00e8le':25s} {'Avec NLP':18s} {'Sans NLP':18s}")
    for name in results_full:
        full_mean, full_std = results_full[name]
        base_mean, base_std = results_base[name]
        print(f"{name:25s} {full_mean:.3f} \u00b1 {full_std:.3f}      "
              f"{base_mean:.3f} \u00b1 {base_std:.3f}")


if __name__ == "__main__":
    main()