"""
PDF Report generation using ReportLab.
Generates professional patient scan reports with prediction results and heatmap.
"""
import os
from datetime import datetime
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
    Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

from app.config import CLASS_DISPLAY, CLASS_COLORS, CLASS_RISK

# Color palette
DARK_BLUE = colors.HexColor("#0f1729")
CYAN = colors.HexColor("#00d4ff")
LIGHT_GRAY = colors.HexColor("#e2e8f0")
MED_GRAY = colors.HexColor("#94a3b8")
WHITE = colors.white
RED = colors.HexColor("#ef4444")
GREEN = colors.HexColor("#22c55e")
ORANGE = colors.HexColor("#f97316")
BLUE = colors.HexColor("#3b82f6")


def _class_color(cls: str):
    hex_map = {
        "glioma": "#ef4444",
        "meningioma": "#f97316",
        "notumor": "#22c55e",
        "pituitary": "#3b82f6",
    }
    return colors.HexColor(hex_map.get(cls, "#94a3b8"))


def generate_pdf_report(
    scan_id: int,
    predicted_class: str,
    confidence: float,
    probabilities: dict,
    original_image_path: str,
    heatmap_image_path: str,
    output_path: str,
    patient_name: str = "Unknown Patient",
    patient_age: int = None,
    notes: str = None,
    doctor_name: str = "AI Diagnostic System",
) -> str:
    """
    Generate a professional PDF report for a brain tumor scan.

    Returns: path to the saved PDF file
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    story = []

    # ── Header ──────────────────────────────────────────────────────────────
    title_style = ParagraphStyle(
        "Title",
        fontSize=22,
        textColor=DARK_BLUE,
        fontName="Helvetica-Bold",
        alignment=TA_CENTER,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "Subtitle",
        fontSize=11,
        textColor=MED_GRAY,
        fontName="Helvetica",
        alignment=TA_CENTER,
        spaceAfter=2,
    )

    story.append(Paragraph("🧠 NeuroScan AI", title_style))
    story.append(Paragraph("Brain Tumor MRI Analysis Report", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=2, color=CYAN, spaceAfter=12))

    # ── Report Info ──────────────────────────────────────────────────────────
    label_style = ParagraphStyle("Label", fontSize=9, textColor=MED_GRAY, fontName="Helvetica")
    value_style = ParagraphStyle("Value", fontSize=10, textColor=DARK_BLUE, fontName="Helvetica-Bold")

    info_data = [
        ["Report ID", f"#SCN-{scan_id:04d}", "Date & Time", datetime.now().strftime("%d %b %Y, %I:%M %p")],
        ["Patient Name", patient_name, "Patient Age", str(patient_age) + " years" if patient_age else "N/A"],
        ["Analyzed By", doctor_name, "Modality", "MRI (T1/T2 Weighted)"],
    ]

    info_table = Table(
        info_data,
        colWidths=[3.5 * cm, 7 * cm, 3.5 * cm, 5 * cm],
    )
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("TEXTCOLOR", (0, 0), (0, -1), MED_GRAY),
        ("TEXTCOLOR", (2, 0), (2, -1), MED_GRAY),
        ("TEXTCOLOR", (1, 0), (1, -1), DARK_BLUE),
        ("TEXTCOLOR", (3, 0), (3, -1), DARK_BLUE),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica"),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
        ("FONTNAME", (3, 0), (3, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.HexColor("#f8fafc"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, LIGHT_GRAY),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("ROUNDEDCORNERS", [4]),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 16))

    # ── Diagnosis Result ─────────────────────────────────────────────────────
    diag_style = ParagraphStyle(
        "Diag",
        fontSize=18,
        textColor=_class_color(predicted_class),
        fontName="Helvetica-Bold",
        alignment=TA_CENTER,
        spaceBefore=8,
        spaceAfter=4,
    )
    conf_style = ParagraphStyle(
        "Conf",
        fontSize=12,
        textColor=MED_GRAY,
        fontName="Helvetica",
        alignment=TA_CENTER,
        spaceAfter=4,
    )
    risk_style = ParagraphStyle(
        "Risk",
        fontSize=10,
        textColor=DARK_BLUE,
        fontName="Helvetica",
        alignment=TA_CENTER,
        spaceAfter=12,
    )

    story.append(Paragraph("DIAGNOSIS", subtitle_style))
    story.append(Paragraph(CLASS_DISPLAY.get(predicted_class, predicted_class), diag_style))
    story.append(Paragraph(f"Confidence: {confidence * 100:.1f}%", conf_style))
    story.append(Paragraph(CLASS_RISK.get(predicted_class, ""), risk_style))
    story.append(HRFlowable(width="100%", thickness=1, color=LIGHT_GRAY, spaceAfter=12))

    # ── Class Probabilities Table ────────────────────────────────────────────
    story.append(Paragraph("Class Probability Distribution", subtitle_style))
    story.append(Spacer(1, 6))

    prob_data = [["Tumor Class", "Probability", "Confidence Bar"]]
    for cls, prob in sorted(probabilities.items(), key=lambda x: -x[1]):
        bar_len = int(prob * 30)
        bar = "█" * bar_len + "░" * (30 - bar_len)
        prob_data.append([
            CLASS_DISPLAY.get(cls, cls),
            f"{prob * 100:.2f}%",
            bar,
        ])

    prob_table = Table(prob_data, colWidths=[5 * cm, 3 * cm, 10 * cm])
    prob_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), DARK_BLUE),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f8fafc"), colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.5, LIGHT_GRAY),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("ALIGN", (1, 0), (1, -1), "CENTER"),
    ]))
    story.append(prob_table)
    story.append(Spacer(1, 16))

    # ── MRI Images ───────────────────────────────────────────────────────────
    story.append(Paragraph("MRI Scan Analysis", subtitle_style))
    story.append(Spacer(1, 6))

    img_width = 7.5 * cm
    img_height = 7.5 * cm

    image_data = []
    image_labels = []

    if os.path.exists(original_image_path):
        image_data.append(RLImage(original_image_path, width=img_width, height=img_height))
        image_labels.append(Paragraph("Original MRI Scan", label_style))
    if heatmap_image_path and os.path.exists(heatmap_image_path):
        image_data.append(RLImage(heatmap_image_path, width=img_width, height=img_height))
        image_labels.append(Paragraph("Grad-CAM Heatmap\n(Red = High Activation)", label_style))

    if image_data:
        img_table = Table([image_data, image_labels], colWidths=[8.5 * cm, 8.5 * cm])
        img_table.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(img_table)

    story.append(Spacer(1, 16))

    # ── Notes ────────────────────────────────────────────────────────────────
    if notes:
        story.append(HRFlowable(width="100%", thickness=1, color=LIGHT_GRAY, spaceAfter=8))
        story.append(Paragraph("Clinical Notes", subtitle_style))
        story.append(Paragraph(notes, ParagraphStyle(
            "Notes", fontSize=10, textColor=DARK_BLUE, fontName="Helvetica", leading=14
        )))
        story.append(Spacer(1, 12))

    # ── Disclaimer ───────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=1, color=LIGHT_GRAY, spaceAfter=8))
    disclaimer = (
        "<b>⚠ Disclaimer:</b> This report is generated by an AI system and is intended "
        "for informational purposes only. It does not constitute a medical diagnosis. "
        "Always consult a qualified medical professional for proper diagnosis and treatment."
    )
    story.append(Paragraph(disclaimer, ParagraphStyle(
        "Disclaimer",
        fontSize=8,
        textColor=MED_GRAY,
        fontName="Helvetica",
        leading=12,
    )))

    # Build PDF
    doc.build(story)
    return output_path
