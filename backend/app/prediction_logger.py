"""
Logging des prédictions en MySQL (XAMPP).
Remplace la version SQLite.
"""
import pymysql
import pymysql.cursors
from datetime import datetime, timezone

DB_CONFIG = {
    "host":     "localhost",
    "port":     3306,
    "user":     "root",
    "password": "",
    "db":       "startup_predictor",
    "charset":  "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}


def get_conn() -> pymysql.connections.Connection:
    return pymysql.connect(**DB_CONFIG)


def init_db() -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS predictions (
                    id                  INT AUTO_INCREMENT PRIMARY KEY,
                    timestamp           DATETIME NOT NULL,
                    secteur             VARCHAR(100) NOT NULL,
                    ville               VARCHAR(100) NOT NULL,
                    budget              DOUBLE NOT NULL,
                    taille_equipe       INT NOT NULL,
                    probabilite_succes  DOUBLE NOT NULL,
                    hors_distribution   TINYINT(1) NOT NULL DEFAULT 0,
                    pitch_fourni        TINYINT(1) NOT NULL DEFAULT 0
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
        conn.commit()


def log_prediction(secteur, ville, budget, taille_equipe,
                   probabilite_succes, hors_distribution, pitch_fourni):
    init_db()
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO predictions
                   (timestamp, secteur, ville, budget, taille_equipe,
                    probabilite_succes, hors_distribution, pitch_fourni)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                (ts, secteur, ville, budget, taille_equipe,
                 round(probabilite_succes, 4), int(hors_distribution), int(pitch_fourni)),
            )
        conn.commit()


def get_stats() -> dict:
    init_db()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) as total FROM predictions")
            total = cur.fetchone()["total"]

            if total == 0:
                return {"total": 0, "moyenne_proba": None, "hors_distribution_pct": None,
                        "avec_pitch_pct": None, "par_secteur": [], "par_ville": [],
                        "evolution_24h": [], "dernieres_predictions": []}

            cur.execute("SELECT AVG(probabilite_succes) as moy FROM predictions")
            moyenne_proba = cur.fetchone()["moy"]

            cur.execute("SELECT COUNT(*) as n FROM predictions WHERE hors_distribution=1")
            hors_dist = cur.fetchone()["n"]

            cur.execute("SELECT COUNT(*) as n FROM predictions WHERE pitch_fourni=1")
            avec_pitch = cur.fetchone()["n"]

            cur.execute("""
                SELECT secteur, COUNT(*) as total,
                       ROUND(AVG(probabilite_succes), 3) as proba_moyenne
                FROM predictions GROUP BY secteur ORDER BY total DESC LIMIT 10
            """)
            par_secteur = cur.fetchall()

            cur.execute("""
                SELECT ville, COUNT(*) as total,
                       ROUND(AVG(probabilite_succes), 3) as proba_moyenne
                FROM predictions GROUP BY ville ORDER BY total DESC
            """)
            par_ville = cur.fetchall()

            cur.execute("""
                SELECT DATE_FORMAT(timestamp, '%Y-%m-%d %H') as heure,
                       COUNT(*) as total
                FROM predictions
                WHERE timestamp >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
                GROUP BY heure ORDER BY heure
            """)
            evolution_24h = cur.fetchall()

            cur.execute("""
                SELECT timestamp, secteur, ville, budget,
                       probabilite_succes, hors_distribution, pitch_fourni
                FROM predictions ORDER BY id DESC LIMIT 20
            """)
            dernieres = cur.fetchall()
            for row in dernieres:
                if hasattr(row["timestamp"], "strftime"):
                    row["timestamp"] = row["timestamp"].strftime("%Y-%m-%d %H:%M:%S")

    return {
        "total": total,
        "moyenne_proba": round(float(moyenne_proba), 3),
        "hors_distribution_pct": round(hors_dist / total * 100, 1),
        "avec_pitch_pct": round(avec_pitch / total * 100, 1),
        "par_secteur": list(par_secteur),
        "par_ville": list(par_ville),
        "evolution_24h": list(evolution_24h),
        "dernieres_predictions": list(dernieres),
    }


def export_csv() -> str:
    init_db()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM predictions ORDER BY id DESC")
            rows = cur.fetchall()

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


def get_conn_for_admin():
    """Alias pour admin_dashboard_router qui importe get_conn directement."""
    return get_conn()
