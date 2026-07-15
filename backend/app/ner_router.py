"""
Endpoint NER : extrait les entités (ORG, SECTEUR_MENTION, TECH, LIEU) d'un
texte libre à l'aide du modèle spaCy fine-tuné sur les pitchs de startups
marocaines (cf. backend/scripts/ner_model/model-best).
"""
from pathlib import Path

import spacy
from fastapi import APIRouter, HTTPException

from app.ner_schemas import NerInput, NerOutput, NerEntity

router = APIRouter()

MODEL_PATH = Path(__file__).resolve().parent.parent / "scripts" / "ner_model" / "model-best"

_nlp = None  # chargé paresseusement, une seule fois (modèle ~45 Mo)


def get_ner_model():
    global _nlp
    if _nlp is None:
        if not MODEL_PATH.exists():
            raise HTTPException(
                status_code=503,
                detail=f"Modèle NER introuvable à {MODEL_PATH}. "
                       f"Lance l'entraînement (prepare_ner_data.py puis "
                       f"spacy train) avant de démarrer l'API.",
            )
        _nlp = spacy.load(str(MODEL_PATH))
    return _nlp


@router.post("/ner", response_model=NerOutput)
def extract_entities(payload: NerInput):
    nlp = get_ner_model()
    doc = nlp(payload.text)
    entities = [
        NerEntity(text=ent.text, label=ent.label_, start=ent.start_char, end=ent.end_char)
        for ent in doc.ents
    ]
    return NerOutput(entities=entities)