"""
Configuration settings loaded from environment variables.
"""
from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    SECRET_KEY: str = "your-super-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    DATABASE_URL: str = "sqlite:///./mri_tumor.db"
    MODEL_PATH: str = "./weights/efficientnet_b4_brain_tumor.pth"
    UPLOAD_DIR: str = "./uploads"
    REPORTS_DIR: str = "./reports"
    HEATMAPS_DIR: str = "./heatmaps"

    class Config:
        env_file = ".env"


settings = Settings()

# Ensure directories exist
for d in [settings.UPLOAD_DIR, settings.REPORTS_DIR, settings.HEATMAPS_DIR, "./weights"]:
    Path(d).mkdir(parents=True, exist_ok=True)

# Class labels for the 4-class problem
CLASS_LABELS = ["glioma", "meningioma", "notumor", "pituitary"]
CLASS_DISPLAY = {
    "glioma": "Glioma",
    "meningioma": "Meningioma",
    "notumor": "No Tumor",
    "pituitary": "Pituitary Tumor",
}
CLASS_COLORS = {
    "glioma": "#ef4444",       # red
    "meningioma": "#f97316",   # orange
    "notumor": "#22c55e",      # green
    "pituitary": "#3b82f6",    # blue
}
CLASS_RISK = {
    "glioma": "High Risk — Immediate medical attention required",
    "meningioma": "Moderate Risk — Medical evaluation recommended",
    "notumor": "No tumor detected — Continue routine checkups",
    "pituitary": "Moderate Risk — Endocrinological evaluation recommended",
}
