# Startup Success Predictor — Maroc

Projet de fin d'études : prédiction de la probabilité de succès des startups
marocaines (volet ML) + pipeline NLP d'extraction des données de financement
depuis la presse économique (volet NLP).

## Structure

```
.
├── backend/      FastAPI — sert le modèle entraîné via /api/predict
├── frontend/     React + Vite — formulaire + visualisation SHAP
└── README.md
```

## Démarrer le backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows (PowerShell: .venv\Scripts\Activate.ps1)
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

⚠️ Le modèle (`models/model.pkl`) et les encodeurs (`models/encoders.pkl`) ne
sont pas inclus — à générer après l'entraînement avec `joblib.dump()`. Tant
qu'ils sont absents, l'API renvoie une erreur 503 explicite plutôt que de
planter silencieusement.

## Démarrer le frontend

```bash
cd frontend
npm install
npm run dev
```

L'app tourne sur http://localhost:5173 et appelle l'API sur
http://localhost:8000/api.

## Étapes restantes

1. Construire le dataset (ADD + start-up.ma + presse économique via NER)
2. Entraîner le modèle (`backend/scripts/train.py` — squelette fourni) et
   sauvegarder `model.pkl` + `encoders.pkl` dans `backend/models/`
3. Ajuster la liste des secteurs/villes dans `backend/app/schemas.py` et
   `frontend/src/components/PredictionForm.jsx` selon le dataset réel
4. Brancher le pipeline NER (volet NLP) en amont pour alimenter
   `backend/data/`
