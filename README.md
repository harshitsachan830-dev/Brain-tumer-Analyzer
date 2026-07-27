# 🧠 NeuroScan AI — Brain Tumor Detection & Classification

A **next-level full-stack AI medical imaging platform** that classifies brain tumors from MRI scans into 4 categories using **EfficientNet-B4** with **Grad-CAM explainability**.

## ✨ Features

- 🔬 **4-Class Tumor Classification** — Glioma, Meningioma, Pituitary Tumor, No Tumor
- 🗺️ **Grad-CAM Heatmaps** — Visual explainability showing where the AI focuses
- 📄 **PDF Report Generation** — Professional patient reports with images + probabilities
- 📊 **Confidence Charts** — Class probability distribution visualization
- 🔐 **JWT Authentication** — Secure login/register with token-based auth
- 📋 **Scan History** — Paginated history with filter by tumor class
- 📈 **Dashboard** — Stats overview with charts

## 🏗️ Tech Stack

| Layer | Technology |
|---|---|
| ML Model | EfficientNet-B4 (PyTorch) |
| Explainability | Grad-CAM |
| Backend API | FastAPI + Uvicorn |
| Database | SQLite + SQLAlchemy |
| Authentication | JWT (python-jose) |
| PDF Reports | ReportLab |
| Frontend | React 18 + Vite |
| Charts | Recharts |
| Animations | Framer Motion |

---

## 🚀 Quick Start

### 1. Dataset Setup

Download from Kaggle: https://www.kaggle.com/datasets/masoudnickparvar/brain-tumor-mri-dataset

Place it in:
```
backend/ml/data/
  ├── Training/
  │   ├── glioma/
  │   ├── meningioma/
  │   ├── notumor/
  │   └── pituitary/
  └── Testing/
      ├── glioma/
      ├── meningioma/
      ├── notumor/
      └── pituitary/
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Train the model (GPU recommended, ~30 epochs)
python -m ml.train --data_dir ml/data --epochs 30 --batch_size 32

# Start the backend server
uvicorn app.main:app --reload --port 8000
```

> **Apple Silicon (M1/M2/M3)?** Training uses MPS automatically.
> **NVIDIA GPU?** Training uses CUDA automatically.
> **CPU only?** Works too, but slower (~2-4 hours for 30 epochs).

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

---

## 📊 Target Model Performance

| Metric | Target |
|---|---|
| Overall Accuracy | > 95% |
| Macro F1-Score | > 0.93 |

EfficientNet-B4 with fine-tuning achieves **~97-98% accuracy** on the Kaggle Brain Tumor MRI dataset.

---

## 📁 Project Structure

```
brain-tumor-project/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # Settings & constants
│   │   ├── auth/                # JWT authentication
│   │   ├── database/            # SQLAlchemy models & schemas
│   │   ├── routers/             # API routes
│   │   ├── services/            # Inference service
│   │   └── utils/               # Grad-CAM & PDF report
│   ├── ml/
│   │   ├── train.py             # Training script
│   │   ├── dataset.py           # Dataset + augmentation
│   │   └── evaluate.py          # Metrics & plots
│   ├── weights/                 # Saved model (.pth)
│   ├── uploads/                 # Uploaded MRI images
│   ├── heatmaps/                # Generated heatmaps
│   ├── reports/                 # Generated PDFs
│   └── requirements.txt
│
└── frontend/
    └── src/
        ├── pages/               # AuthPage, Dashboard, ScanPage, HistoryPage
        ├── components/          # Navbar, ProtectedRoute
        ├── services/            # API client (Axios)
        ├── store/               # Zustand auth store
        └── utils/               # Date utilities
```

---

## 🔧 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login & get JWT |
| GET | `/api/v1/auth/me` | Get current user |
| POST | `/api/v1/scans/predict` | Analyze MRI scan |
| GET | `/api/v1/scans/` | Get scan history |
| GET | `/api/v1/scans/dashboard` | Dashboard stats |
| GET | `/api/v1/scans/{id}/heatmap` | Get Grad-CAM heatmap |
| GET | `/api/v1/scans/{id}/report` | Download PDF report |
| DELETE | `/api/v1/scans/{id}` | Delete a scan |

API docs: http://localhost:8000/docs

---

## ⚠️ Disclaimer

This system is for **educational and research purposes only**. It does not constitute a medical diagnosis. Always consult a qualified medical professional.
