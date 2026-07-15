"""
Logging des prédictions en SQLite.
Persiste entre les sessions, léger, sans dépendance externe.
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "predictions.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp           TEXT NOT NULL,
                secteur             TEXT NOT NULL,
                ville               TEXT NOT NULL,
                budget              REAL NOT NULL,
                taille_equipe       INTEGER NOT NULL,
                probabilite_succes  REAL NOT NULL,
                hors_distribution   INTEGER NOT NULL DEFAULT 0,
                pitch_fourni        INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.commit()


def log_prediction(secteur, ville, budget, taille_equipe,
                   probabilite_succes, hors_distribution, pitch_fourni):
    init_db()
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO predictions
               (timestamp, secteur, ville, budget, taille_equipe,
                probabilite_succes, hors_distribution, pitch_fourni)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (ts, secteur, ville, budget, taille_equipe,
             round(probabilite_succes, 4), int(hors_distribution), int(pitch_fourni)),
        )
        conn.commit()


def get_stats() -> dict:
    init_db()
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
        if total == 0:
            return {"total": 0, "moyenne_proba": None, "hors_distribution_pct": None,
                    "avec_pitch_pct": None, "par_secteur": [], "par_ville": [],
                    "evolution_24h": [], "dernieres_predictions": []}

        moyenne_proba = conn.execute("SELECT AVG(probabilite_succes) FROM predictions").fetchone()[0]
        hors_dist = conn.execute("SELECT COUNT(*) FROM predictions WHERE hors_distribution=1").fetchone()[0]
        avec_pitch = conn.execute("SELECT COUNT(*) FROM predictions WHERE pitch_fourni=1").fetchone()[0]

        par_secteur = [dict(r) for r in conn.execute("""
            SELECT secteur, COUNT(*) as total,
                   ROUND(AVG(probabilite_succes),3) as proba_moyenne
            FROM predictions GROUP BY secteur ORDER BY total DESC LIMIT 10
        """).fetchall()]

        par_ville = [dict(r) for r in conn.execute("""
            SELECT ville, COUNT(*) as total,
                   ROUND(AVG(probabilite_succes),3) as proba_moyenne
            FROM predictions GROUP BY ville ORDER BY total DESC
        """).fetchall()]

        evolution_24h = [dict(r) for r in conn.execute("""
            SELECT SUBSTR(timestamp,1,13) as heure, COUNT(*) as total
            FROM predictions WHERE timestamp >= datetime('now','-24 hours')
            GROUP BY heure ORDER BY heure
        """).fetchall()]

        dernieres = [dict(r) for r in conn.execute("""
            SELECT timestamp, secteur, ville, budget,
                   probabilite_succes, hors_distribution, pitch_fourni
            FROM predictions ORDER BY id DESC LIMIT 20
        """).fetchall()]

        return {
            "total": total,
            "moyenne_proba": round(float(moyenne_proba), 3),
            "hors_distribution_pct": round(hors_dist / total * 100, 1),
            "avec_pitch_pct": round(avec_pitch / total * 100, 1),
            "par_secteur": par_secteur,
            "par_ville": par_ville,
            "evolution_24h": evolution_24h,
            "dernieres_predictions": dernieres,
        }


def export_csv() -> str:
    init_db()
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM predictions ORDER BY id DESC").fetchall()
    header = "id,timestamp,secteur,ville,budget,taille_equipe,probabilite_succes,hors_distribution,pitch_fourni\n"
    if not rows:
        return header
    lines = [
        f"{r['id']},{r['timestamp']},{r['secteur']},{r['ville']},"
        f"{r['budget']},{r['taille_equipe']},{r['probabilite_succes']},"
        f"{r['hors_distribution']},{r['pitch_fourni']}"
        for r in rows
    ]
    return header + "\n".join(lines)