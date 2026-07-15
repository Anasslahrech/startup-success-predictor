"""
Endpoint d'export PDF : génère un rapport one-page reprenant la prédiction
(probabilité, contributions SHAP, avertissements de distribution) pour
téléchargement direct depuis le frontend -- utile en démo de soutenance
pour repartir avec un livrable concret.
"""
import io
from datetime import datetime

import matplotlib
matplotlib.use("Agg")  # backend non-interactif, pas de serveur d'affichage
import matplotlib.pyplot as plt

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image,
)

from app.schemas import PredictionInput, PredictionOutput

router = APIRouter()

SECTEUR_LABELS = {
    "adtech_martech": "Adtech & Martech",
    "cleantech_greentech": "Cleantech & Greentech",
    "entertainment_mediatech": "Entertainment & Mediatech",
    "fintech_assurtech": "Fintech & Assurtech",
    "foodtech_agritech": "Foodtech & Agritech",
    "healthtech_biotech_medtech": "Healthtech, Biotech & Medtech",
    "hr_worktech_edtech": "RH, Worktech & Edtech",
    "legaltech": "Legaltech",
    "mobility_logistics_proptech": "Mobilité, Logistique & Proptech",
    "retailtech_e_commerce": "Retailtech & E-commerce",
    "sportech": "Sportech",
    "telecom_iot_cloud": "Télécom, IoT & Cloud",
    "traveltech_spacetech": "Traveltech & Spacetech",
}

FEATURE_LABELS = {
    "budget": "Budget",
    "secteur": "Secteur",
    "taille_equipe": "Taille équipe",
    "ville": "Ville",
    "pitch_longueur": "Longueur du pitch",
    "pitch_score_traction": "Score traction (pitch)",
    "pitch_sentiment": "Sentiment (pitch)",
}


def _generer_graphique_shap(shap_values: list) -> io.BytesIO:
    """Génère un graphique horizontal des contributions SHAP en image PNG,
    pour insertion dans le PDF (ReportLab ne sait pas tracer de charts)."""
    labels = [FEATURE_LABELS.get(s.feature, s.feature) for s in shap_values]
    impacts = [s.impact for s in shap_values]

    order = sorted(range(len(impacts)), key=lambda i: impacts[i])
    labels = [labels[i] for i in order]
    impacts = [impacts[i] for i in order]
    colors_bars = ["#16a34a" if v >= 0 else "#dc2626" for v in impacts]

    fig, ax = plt.subplots(figsize=(6, 2.6))
    ax.barh(labels, impacts, color=colors_bars)
    ax.axvline(0, color="#9ca3af", linewidth=0.8)
    ax.set_xlabel("Contribution à la probabilité de succès (SHAP)", fontsize=8)
    ax.tick_params(labelsize=8)
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf


def generer_pdf_rapport(payload: PredictionInput, result: PredictionOutput) -> io.BytesIO:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        topMargin=2 * cm, bottomMargin=2 * cm, leftMargin=2 * cm, rightMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleCustom", parent=styles["Title"], fontSize=18, spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "SubtitleCustom", parent=styles["Normal"], fontSize=9, textColor=colors.grey, spaceAfter=20,
    )
    h2_style = ParagraphStyle(
        "H2Custom", parent=styles["Heading2"], fontSize=12, spaceBefore=14, spaceAfter=8,
    )
    normal = styles["Normal"]

    story = []

    story.append(Paragraph("Rapport de prédiction — Succès de startup", title_style))
    date_str = datetime.now().strftime("%d/%m/%Y à %H:%M")
    story.append(Paragraph(
        f"Généré le {date_str} — PFE Recherche IA, prédiction du succès des "
        f"startups marocaines", subtitle_style,
    ))

    # --- Résultat principal ---
    pct = round(result.probabilite_succes * 100)
    couleur_resultat = "#16a34a" if pct >= 60 else "#d97706" if pct >= 35 else "#dc2626"
    story.append(Paragraph("Résultat", h2_style))

    # Pourcentage et sous-texte sur deux Paragraph distincts (mélanger deux
    # tailles de police dans un seul Paragraph via <font size=...> casse
    # l'alignement vertical et provoque un chevauchement visuel).
    pct_style = ParagraphStyle(
        "pct", parent=normal, fontSize=32, textColor=colors.HexColor(couleur_resultat),
        fontName="Helvetica-Bold", spaceAfter=2, leading=36,
    )
    story.append(Paragraph(f"{pct}%", pct_style))
    story.append(Paragraph(
        "de probabilité de succès estimée",
        ParagraphStyle("pctsub", parent=normal, fontSize=10, textColor=colors.HexColor("#6b7280")),
    ))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        f"Estimation basée sur {result.taille_echantillon} startups marocaines réelles "
        f"— à interpréter avec prudence sur un échantillon de cette taille.",
        ParagraphStyle("note", parent=normal, fontSize=8, textColor=colors.grey),
    ))

    # --- Avertissements ---
    if result.avertissements_distribution:
        story.append(Spacer(1, 10))
        story.append(Paragraph("⚠ Confiance limitée pour cette saisie", ParagraphStyle(
            "warn", parent=normal, fontSize=10, textColor=colors.HexColor("#b45309"),
        )))
        for msg in result.avertissements_distribution:
            story.append(Paragraph(f"• {msg}", ParagraphStyle(
                "warnitem", parent=normal, fontSize=8.5, textColor=colors.HexColor("#92400e"),
                leftIndent=10,
            )))

    # --- Profil saisi ---
    story.append(Paragraph("Profil saisi", h2_style))
    secteur_label = SECTEUR_LABELS.get(payload.secteur, payload.secteur)
    profil_data = [
        ["Budget initial", f"{payload.budget:,.0f} MAD".replace(",", " ")],
        ["Secteur", secteur_label],
        ["Taille de l'équipe", str(payload.taille_equipe)],
        ["Ville", payload.ville.capitalize()],
    ]
    if payload.pitch:
        pitch_court = payload.pitch if len(payload.pitch) <= 200 else payload.pitch[:197] + "…"
        profil_data.append(["Pitch", pitch_court])

    table = Table(profil_data, colWidths=[4 * cm, 11 * cm])
    table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#6b7280")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -2), 0.5, colors.HexColor("#e5e7eb")),
    ]))
    story.append(table)

    # --- Graphique SHAP ---
    story.append(Paragraph("Contribution de chaque facteur (SHAP)", h2_style))
    chart_buf = _generer_graphique_shap(result.shap_values)
    story.append(Image(chart_buf, width=15 * cm, height=6.5 * cm))

    # --- Footer méthodologique ---
    story.append(Spacer(1, 16))
    story.append(Paragraph(
        "Modèle RandomForest entraîné sur un dataset réel de startups marocaines "
        "(scraping start-up.ma), avec features ML (budget, secteur, taille d'équipe, "
        "ville) et NLP (longueur, score de traction et sentiment extraits du pitch). "
        "Document généré automatiquement, à but démonstratif académique.",
        ParagraphStyle("footer", parent=normal, fontSize=7.5, textColor=colors.grey),
    ))

    doc.build(story)
    buf.seek(0)
    return buf


@router.post("/predict/pdf")
def predict_pdf(payload: PredictionInput):
    # Réutilise la logique de prédiction existante plutôt que de la dupliquer
    from app.predict import predict as predict_endpoint
    result = predict_endpoint(payload)

    pdf_buf = generer_pdf_rapport(payload, result)
    filename = f"rapport_prediction_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    return StreamingResponse(
        pdf_buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )