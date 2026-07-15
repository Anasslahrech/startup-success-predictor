from typing import Literal, List, Optional

from pydantic import BaseModel, Field

Secteur = Literal[
    "adtech_martech", "cleantech_greentech", "entertainment_mediatech",
    "fintech_assurtech", "foodtech_agritech", "healthtech_biotech_medtech",
    "hr_worktech_edtech", "legaltech", "mobility_logistics_proptech",
    "retailtech_e_commerce", "sportech", "telecom_iot_cloud", "traveltech_spacetech",
]
Ville = Literal[
    "casablanca", "rabat", "tanger", "marrakech", "fes", "agadir", "autre",
]


class PredictionInput(BaseModel):
    budget: float = Field(..., gt=0, description="Budget / capital initial en MAD")
    secteur: Secteur
    taille_equipe: int = Field(..., ge=1, le=500)
    valorisation: int = Field(
        default=0, ge=0, le=5,
        description=(
            "Rang ordinal de la valorisation estimée (0-5) : "
            "0 = < 1 MDH, 1 = 1-10 MDH, 2 = 10-25 MDH, "
            "3 = 25-50 MDH, 4 = 50-100 MDH, 5 = 100-200 MDH. "
            "Défaut 0 si inconnu."
        ),
    )
    ville: Ville
    pitch: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Pitch / description courte de la startup (optionnel).",
    )


class ShapContribution(BaseModel):
    feature: str
    value: float
    impact: float


class PredictionOutput(BaseModel):
    probabilite_succes: float
    shap_values: List[ShapContribution]
    taille_echantillon: int = Field(
        description="Nombre de startups utilisées pour entraîner le modèle."
    )
    avertissements_distribution: List[str] = Field(
        default_factory=list,
        description="Avertissements si la saisie sort de la distribution d'entraînement.",
    )