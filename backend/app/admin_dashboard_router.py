"""
Endpoints du tableau de bord admin.
GET  /api/admin/status     - health check
GET  /api/admin/dashboard  - statistiques agrégées des prédictions
GET  /api/admin/export-csv - export CSV de toutes les prédictions
DELETE /api/admin/logs     - vide la base de logs
"""
from fastapi import APIRouter
from fastapi.responses import PlainTextResponse
from app.prediction_logger import get_stats, export_csv, init_db, get_conn

router = APIRouter()

@router.get("/admin/status")
def status():
    return {"status": "ok"}

@router.get("/admin/dashboard")
def dashboard():
    return get_stats()

@router.get("/admin/export-csv", response_class=PlainTextResponse)
def export():
    csv_content = export_csv()
    return PlainTextResponse(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=predictions_log.csv"},
    )

@router.delete("/admin/logs")
def clear_logs():
    init_db()
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
        conn.execute("DELETE FROM predictions")
        conn.commit()
    return {"status": "ok", "supprimées": count}
