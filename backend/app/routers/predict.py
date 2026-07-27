"""
Prediction router — upload MRI, run inference, get results, manage scan history.
"""
import os
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.database import get_db
from app.database import models, schemas
from app.auth.auth_utils import get_current_user
from app.services.inference import run_inference
from app.config import settings

router = APIRouter(prefix="/scans", tags=["Scans"])

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}
MAX_FILE_SIZE_MB = 20


@router.post("/predict", response_model=schemas.PredictionResult)
async def predict(
    file: UploadFile = File(...),
    patient_name: Optional[str] = Form(None),
    patient_age: Optional[int] = Form(None),
    notes: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Upload an MRI image and get brain tumor classification results."""

    # ── Validate file ─────────────────────────────────────────────────────
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext}' not supported. Allowed: {ALLOWED_EXTENSIONS}"
        )

    # ── Save uploaded file ────────────────────────────────────────────────
    unique_name = f"{uuid.uuid4().hex}{ext}"
    upload_path = os.path.join(settings.UPLOAD_DIR, unique_name)

    content = await file.read()
    if len(content) > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE_MB}MB"
        )

    with open(upload_path, "wb") as f:
        f.write(content)

    # ── Create DB scan record (pre-inference) ─────────────────────────────
    scan = models.Scan(
        user_id=current_user.id,
        original_image_path=upload_path,
        predicted_class="processing",
        confidence=0.0,
        probabilities={},
        patient_name=patient_name or current_user.name,
        patient_age=patient_age,
        notes=notes,
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)

    # ── Run inference pipeline ────────────────────────────────────────────
    try:
        results = run_inference(
            image_path=upload_path,
            scan_id=scan.id,
            patient_name=patient_name or current_user.name,
            patient_age=patient_age,
            notes=notes,
        )
    except Exception as e:
        db.delete(scan)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Inference failed: {str(e)}"
        )

    # ── Update DB with results ────────────────────────────────────────────
    scan.predicted_class = results["predicted_class"]
    scan.confidence = results["confidence"]
    scan.probabilities = results["probabilities"]
    scan.heatmap_image_path = results["heatmap_path"]
    scan.report_path = results["report_path"]
    db.commit()
    db.refresh(scan)

    return schemas.PredictionResult(
        predicted_class=results["predicted_class"],
        display_name=results["display_name"],
        confidence=results["confidence"],
        probabilities=results["probabilities"],
        risk_level=results["risk_level"],
        scan_id=scan.id,
        heatmap_url=f"/scans/{scan.id}/heatmap",
        report_url=f"/scans/{scan.id}/report",
    )


@router.get("/", response_model=schemas.ScanListResponse)
def get_scan_history(
    page: int = 1,
    per_page: int = 10,
    tumor_class: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Get paginated scan history for the current user."""
    query = db.query(models.Scan).filter(models.Scan.user_id == current_user.id)

    if tumor_class:
        query = query.filter(models.Scan.predicted_class == tumor_class)

    total = query.count()
    scans = (
        query.order_by(models.Scan.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    return schemas.ScanListResponse(
        scans=[schemas.ScanResponse.model_validate(s) for s in scans],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/dashboard", response_model=schemas.DashboardStats)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Get dashboard statistics for the current user."""
    scans = db.query(models.Scan).filter(
        models.Scan.user_id == current_user.id,
        models.Scan.predicted_class != "processing"
    ).all()

    class_breakdown = {}
    for scan in scans:
        cls = scan.predicted_class
        class_breakdown[cls] = class_breakdown.get(cls, 0) + 1

    tumor_detected = sum(v for k, v in class_breakdown.items() if k != "notumor")
    no_tumor = class_breakdown.get("notumor", 0)

    recent_scans = (
        db.query(models.Scan)
        .filter(models.Scan.user_id == current_user.id)
        .order_by(models.Scan.created_at.desc())
        .limit(5)
        .all()
    )

    return schemas.DashboardStats(
        total_scans=len(scans),
        tumor_detected=tumor_detected,
        no_tumor=no_tumor,
        class_breakdown=class_breakdown,
        recent_scans=[schemas.ScanResponse.model_validate(s) for s in recent_scans],
    )


@router.get("/{scan_id}", response_model=schemas.ScanResponse)
def get_scan(
    scan_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Get details of a specific scan."""
    scan = db.query(models.Scan).filter(
        models.Scan.id == scan_id,
        models.Scan.user_id == current_user.id
    ).first()

    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    return schemas.ScanResponse.model_validate(scan)


@router.get("/{scan_id}/heatmap")
def get_heatmap(
    scan_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Download or view the Grad-CAM heatmap image for a scan."""
    scan = db.query(models.Scan).filter(
        models.Scan.id == scan_id,
        models.Scan.user_id == current_user.id
    ).first()

    if not scan or not scan.heatmap_image_path:
        raise HTTPException(status_code=404, detail="Heatmap not found")

    return FileResponse(scan.heatmap_image_path, media_type="image/jpeg")


@router.get("/{scan_id}/original")
def get_original_image(
    scan_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Get the original uploaded MRI image."""
    scan = db.query(models.Scan).filter(
        models.Scan.id == scan_id,
        models.Scan.user_id == current_user.id
    ).first()

    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    ext = os.path.splitext(scan.original_image_path)[1].lower()
    media_type = "image/jpeg" if ext in [".jpg", ".jpeg"] else "image/png"
    return FileResponse(scan.original_image_path, media_type=media_type)


@router.get("/{scan_id}/report")
def download_report(
    scan_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Download the PDF report for a scan."""
    scan = db.query(models.Scan).filter(
        models.Scan.id == scan_id,
        models.Scan.user_id == current_user.id
    ).first()

    if not scan or not scan.report_path:
        raise HTTPException(status_code=404, detail="Report not found")

    return FileResponse(
        scan.report_path,
        media_type="application/pdf",
        filename=f"brain_tumor_report_scan_{scan_id}.pdf"
    )


@router.delete("/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scan(
    scan_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Delete a scan and its associated files."""
    scan = db.query(models.Scan).filter(
        models.Scan.id == scan_id,
        models.Scan.user_id == current_user.id
    ).first()

    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    # Clean up files
    for path in [scan.original_image_path, scan.heatmap_image_path, scan.report_path]:
        if path and os.path.exists(path):
            os.remove(path)

    db.delete(scan)
    db.commit()
