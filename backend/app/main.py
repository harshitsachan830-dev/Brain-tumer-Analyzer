"""
FastAPI application entry point.
Configures CORS, mounts routers, loads ML model on startup.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.database import engine, Base
from app.auth.auth_router import router as auth_router
from app.routers.predict import router as scan_router
from app.services.inference import load_model


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load model weights and create DB tables on startup."""
    print("🚀 Starting NeuroScan AI backend...")
    Base.metadata.create_all(bind=engine)
    load_model()
    print("✅ Backend ready!")
    yield
    print("👋 Shutting down...")


app = FastAPI(
    title="NeuroScan AI — Brain Tumor Detection API",
    description=(
        "Next-generation brain tumor classification from MRI scans. "
        "Powered by EfficientNet-B4 with Grad-CAM explainability."
    ),
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS — allow React frontend (Vite default port 5173) ────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth_router, prefix="/api/v1")
app.include_router(scan_router, prefix="/api/v1")


@app.get("/", tags=["Health"])
def root():
    return {
        "status": "healthy",
        "service": "NeuroScan AI Backend",
        "version": "2.0.0",
        "docs": "/docs",
    }


@app.get("/api/v1/health", tags=["Health"])
def health():
    return {"status": "ok", "message": "NeuroScan AI is running"}
