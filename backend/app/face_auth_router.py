"""
Auth admin par reconnaissance faciale.
Endpoints : /api/admin/status, /api/admin/enroll, /api/admin/login
"""
import base64
import io
import json
from pathlib import Path

import cv2
import face_recognition
import numpy as np
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List

router = APIRouter()

EMBEDDINGS_PATH = Path(__file__).resolve().parent.parent / "data" / "face_embeddings.json"


def _b64_to_rgb(b64: str) -> np.ndarray:
    """Décode un dataURL base64 JPEG/PNG → array RGB."""
    if "," in b64:
        b64 = b64.split(",", 1)[1]
    img_bytes = base64.b64decode(b64)
    arr = np.frombuffer(img_bytes, dtype=np.uint8)
    bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError("Image invalide.")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def _load_embeddings() -> List[List[float]]:
    if not EMBEDDINGS_PATH.exists():
        return []
    with open(EMBEDDINGS_PATH, "r") as f:
        return json.load(f)


def _save_embeddings(embeddings: List[List[float]]) -> None:
    EMBEDDINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(EMBEDDINGS_PATH, "w") as f:
        json.dump(embeddings, f)


class EnrollPayload(BaseModel):
    photos: List[str]  # liste de dataURL base64


class LoginPayload(BaseModel):
    photo: str  # dataURL base64


@router.get("/admin/status")
def status():
    embeddings = _load_embeddings()
    return {"enrolled": len(embeddings) > 0, "photos_utilisees": len(embeddings)}


@router.post("/admin/enroll")
def enroll(payload: EnrollPayload):
    if not payload.photos:
        raise HTTPException(status_code=400, detail="Aucune photo fournie.")

    embeddings = []
    for i, b64 in enumerate(payload.photos):
        try:
            rgb = _b64_to_rgb(b64)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=f"Photo {i+1} invalide : {e}")

        faces = face_recognition.face_encodings(rgb)
        if not faces:
            raise HTTPException(
                status_code=400,
                detail=f"Aucun visage détecté sur la photo {i+1}. Réessayez."
            )
        embeddings.append(faces[0].tolist())

    _save_embeddings(embeddings)
    return {
        "status": "ok",
        "message": f"Visage enregistré avec {len(embeddings)} photo(s).",
        "photos_utilisees": len(embeddings),
    }


@router.post("/admin/login")
def login(payload: LoginPayload):
    embeddings = _load_embeddings()
    if not embeddings:
        raise HTTPException(
            status_code=403,
            detail="Aucun visage enregistré. Faites d'abord l'enrôlement."
        )

    try:
        rgb = _b64_to_rgb(payload.photo)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    faces = face_recognition.face_encodings(rgb)
    if not faces:
        raise HTTPException(status_code=401, detail="Aucun visage détecté.")

    known = np.array(embeddings)
    distances = face_recognition.face_distance(known, faces[0])
    best = float(distances.min())
    confiance = round(1.0 - best, 4)

    SEUIL = 0.55
    if best > SEUIL:
        raise HTTPException(status_code=401, detail="Visage non reconnu.")

    return {
        "access_token": "admin-token-ismagi",
        "confiance": confiance,
        "status": "ok",
    }


@router.delete("/admin/face")
def delete_face():
    if EMBEDDINGS_PATH.exists():
        EMBEDDINGS_PATH.unlink()
    return {"status": "ok", "message": "Visage supprimé."}
