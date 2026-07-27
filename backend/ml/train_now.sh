#!/bin/bash
# ────────────────────────────────────────────────────────────────
# NeuroScan AI — One-command train script
# Run from: brain-tumor-project/backend/
#   bash ml/train_now.sh
# ────────────────────────────────────────────────────────────────

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(dirname "$SCRIPT_DIR")"
cd "$BACKEND_DIR"

echo ""
echo "🧠 NeuroScan AI — Training Pipeline"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Activate virtual environment
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
    echo "✅ Virtual environment activated"
else
    echo "❌ venv not found. Run: python3 -m venv venv && pip install -r requirements.txt"
    exit 1
fi

# Check dataset
if [ ! -d "ml/data/Training/glioma" ] || [ -z "$(ls -A ml/data/Training/glioma 2>/dev/null)" ]; then
    echo ""
    echo "📦 Dataset not found! Running downloader..."
    echo ""
    python3 ml/download_dataset.py
    echo ""
fi

# Verify dataset again
if [ ! -d "ml/data/Training/glioma" ]; then
    echo "❌ Dataset still not found. Please follow the manual instructions above."
    exit 1
fi

# Count images
TRAIN_COUNT=$(find ml/data/Training -name "*.jpg" -o -name "*.png" 2>/dev/null | wc -l | tr -d ' ')
echo "✅ Dataset ready: $TRAIN_COUNT training images"

# Detect GPU
python3 -c "
import torch
if torch.cuda.is_available():
    print(f'🚀 CUDA GPU: {torch.cuda.get_device_name(0)}')
elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
    print('🍎 Apple Silicon MPS detected')
else:
    print('💻 CPU only (training will take longer)')
"

echo ""
echo "🏋️  Starting training (30 epochs)..."
echo "   This will take: ~20-40 min on GPU, ~2-4 hours on CPU"
echo "   Best model saved to: weights/efficientnet_b4_brain_tumor.pth"
echo ""

# Run training
python3 -m ml.train \
    --data_dir ml/data \
    --weights_dir weights \
    --epochs 30 \
    --warmup_epochs 5 \
    --batch_size 32 \
    --warmup_lr 1e-3 \
    --finetune_lr 1e-4 \
    --patience 10

echo ""
echo "🎉 Training complete!"
echo "   Now start the backend: uvicorn app.main:app --reload --port 8000"
echo ""
