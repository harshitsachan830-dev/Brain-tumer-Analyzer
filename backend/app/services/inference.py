"""
Model inference service.
Loads EfficientNet-B4, runs prediction, generates Grad-CAM heatmap and PDF report.
"""
# ── SSL fix for macOS Python 3.14 ─────────────────────────────────────────
import ssl
try:
    import certifi
    ssl._create_default_https_context = lambda: ssl.create_default_context(cafile=certifi.where())
except ImportError:
    ssl._create_default_https_context = ssl._create_unverified_context
# ─────────────────────────────────────────────────────────────────────────────

import os
import uuid
import torch
import torchvision.transforms as transforms
from PIL import Image
from pathlib import Path
from typing import Optional
from torchvision.models import efficientnet_b4, EfficientNet_B4_Weights

from app.config import settings, CLASS_LABELS, CLASS_DISPLAY, CLASS_RISK
from app.utils.gradcam import GradCAM, generate_heatmap_overlay
from app.utils.report import generate_pdf_report

# ── Device selection: CUDA > MPS (Apple Silicon) > CPU ──────────────────────
def get_device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


DEVICE = get_device()

# ── Image preprocessing pipeline (must match training) ──────────────────────
TRANSFORM = transforms.Compose([
    transforms.Resize((380, 380)),  # EfficientNet-B4 default input
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406],
                         std=[0.229, 0.224, 0.225]),
])

# ── Model singleton ──────────────────────────────────────────────────────────
_model = None
_gradcam = None


def _build_model() -> torch.nn.Module:
    """Build EfficientNet-B4 with custom classifier head."""
    model = efficientnet_b4(weights=None)
    num_features = model.classifier[1].in_features
    model.classifier = torch.nn.Sequential(
        torch.nn.Dropout(p=0.4, inplace=True),
        torch.nn.Linear(num_features, 4),
    )
    return model


def load_model():
    """Load model weights from disk. Called once at application startup."""
    global _model, _gradcam

    model = _build_model()
    model_path = settings.MODEL_PATH

    if os.path.exists(model_path):
        print(f"✅ Loading model weights from {model_path}")
        state_dict = torch.load(model_path, map_location=DEVICE)
        model.load_state_dict(state_dict)
    else:
        print(
            f"⚠️  No trained weights found at {model_path}. "
            "Using untrained model — run backend/ml/train.py first!\n"
            "For testing, predictions will be random."
        )

    model = model.to(DEVICE)
    model.eval()
    _model = model

    # Grad-CAM hooks on the last conv block of EfficientNet-B4
    # features[-1] is the final MBConv block's output
    target_layer = model.features[-1]
    _gradcam = GradCAM(model, target_layer)

    print(f"✅ Model ready on device: {DEVICE}")


def get_model():
    if _model is None:
        raise RuntimeError("Model not loaded. Call load_model() first.")
    return _model


def preprocess_image(image_path: str) -> torch.Tensor:
    """Load and preprocess an image for inference."""
    img = Image.open(image_path).convert("RGB")
    tensor = TRANSFORM(img).unsqueeze(0).to(DEVICE)
    return tensor


def run_inference(
    image_path: str,
    scan_id: int,
    patient_name: str = "Unknown Patient",
    patient_age: Optional[int] = None,
    notes: Optional[str] = None,
) -> dict:
    """
    Full inference pipeline:
    1. Preprocess image
    2. Run EfficientNet-B4 forward pass
    3. Generate Grad-CAM heatmap
    4. Generate PDF report
    5. Return results dict

    Returns:
        dict with keys: predicted_class, display_name, confidence,
                        probabilities, risk_level, heatmap_path, report_path
    """
    model = get_model()

    # ── 1. Preprocess ────────────────────────────────────────────────────────
    input_tensor = preprocess_image(image_path)

    # ── 2. Inference ─────────────────────────────────────────────────────────
    with torch.no_grad():
        logits = model(input_tensor)
        probs = torch.softmax(logits, dim=1)[0]

    probs_dict = {cls: float(probs[i]) for i, cls in enumerate(CLASS_LABELS)}
    predicted_idx = probs.argmax().item()
    predicted_class = CLASS_LABELS[predicted_idx]
    confidence = float(probs[predicted_idx])

    # ── 3. Grad-CAM ──────────────────────────────────────────────────────────
    # Run separately with gradients enabled
    input_grad = preprocess_image(image_path)  # fresh tensor, no no_grad
    cam, _ = _gradcam.generate(input_grad, class_idx=predicted_idx)

    heatmap_filename = f"heatmap_{scan_id}_{uuid.uuid4().hex[:8]}.jpg"
    heatmap_path = os.path.join(settings.HEATMAPS_DIR, heatmap_filename)
    generate_heatmap_overlay(image_path, cam, heatmap_path)

    # ── 4. PDF Report ────────────────────────────────────────────────────────
    report_filename = f"report_{scan_id}_{uuid.uuid4().hex[:8]}.pdf"
    report_path = os.path.join(settings.REPORTS_DIR, report_filename)
    generate_pdf_report(
        scan_id=scan_id,
        predicted_class=predicted_class,
        confidence=confidence,
        probabilities=probs_dict,
        original_image_path=image_path,
        heatmap_image_path=heatmap_path,
        output_path=report_path,
        patient_name=patient_name,
        patient_age=patient_age,
        notes=notes,
    )

    return {
        "predicted_class": predicted_class,
        "display_name": CLASS_DISPLAY.get(predicted_class, predicted_class),
        "confidence": confidence,
        "probabilities": probs_dict,
        "risk_level": CLASS_RISK.get(predicted_class, ""),
        "heatmap_path": heatmap_path,
        "report_path": report_path,
    }
