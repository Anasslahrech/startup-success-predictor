from pathlib import Path

import joblib

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
MODEL_PATH = MODELS_DIR / "model.pkl"
ENCODERS_PATH = MODELS_DIR / "encoders.pkl"

_model = None
_encoders = None


def get_model():
    global _model
    if _model is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Modèle introuvable à {MODEL_PATH}. "
                "Lance scripts/train.py puis sauvegarde-le avec joblib.dump()."
            )
        _model = joblib.load(MODEL_PATH)
    return _model


def get_encoders():
    global _encoders
    if _encoders is None:
        if not ENCODERS_PATH.exists():
            raise FileNotFoundError(
                f"Encodeurs introuvables à {ENCODERS_PATH}. "
                "Ils sont générés en même temps que le modèle dans scripts/train.py."
            )
        _encoders = joblib.load(ENCODERS_PATH)
    return _encoders
