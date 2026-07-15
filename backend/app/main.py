from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.predict import router as predict_router
from app.dataset_stats_router import router as dataset_stats_router
from app.pdf_report_router import router as pdf_report_router
from app.face_auth_router import router as face_auth_router
from app.admin_dashboard_router import router as admin_dashboard_router

app = FastAPI(
    title="Startup Success Predictor API",
    description="Prédiction de la probabilité de succès des startups marocaines",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(predict_router, prefix="/api")
app.include_router(dataset_stats_router, prefix="/api")
app.include_router(pdf_report_router, prefix="/api")
app.include_router(face_auth_router, prefix="/api")
app.include_router(admin_dashboard_router, prefix="/api")


@app.get("/")
def root():
    return {"status": "ok", "service": "startup-success-predictor"}
