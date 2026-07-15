from typing import List

from pydantic import BaseModel, Field


class NerInput(BaseModel):
    text: str = Field(
        ..., min_length=1, max_length=1000,
        description="Texte à analyser (pitch de startup ou texte libre).",
    )


class NerEntity(BaseModel):
    text: str
    label: str
    start: int
    end: int


class NerOutput(BaseModel):
    entities: List[NerEntity]