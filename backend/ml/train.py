"""
Training script for EfficientNet-B4 Brain Tumor Classifier.

Usage:
    python -m ml.train --data_dir ml/data --epochs 30 --batch_size 16

Strategy:
    Phase 1 (epochs 1-5):  Freeze backbone, train classifier head only (fast warmup)
    Phase 2 (epochs 6-30): Unfreeze top conv blocks, fine-tune end-to-end (high accuracy)
"""
# ── SSL fix for macOS Python 3.14 (must be FIRST) ────────────────────────────
import ssl
try:
    import certifi
    ssl._create_default_https_context = lambda: ssl.create_default_context(cafile=certifi.where())
except ImportError:
    ssl._create_default_https_context = ssl._create_unverified_context
# ─────────────────────────────────────────────────────────────────────────────

import os
import sys
import time
import argparse
from pathlib import Path

import torch
import torch.nn as nn
import torch.optim as optim
from torch.optim.lr_scheduler import CosineAnnealingLR, LinearLR
from torchvision.models import efficientnet_b4, EfficientNet_B4_Weights
from tqdm import tqdm

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
from ml.dataset import get_dataloaders, CLASS_LABELS
from ml.evaluate import evaluate_model, plot_training_history

# ── Device ───────────────────────────────────────────────────────────────────
def get_device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def build_model(num_classes: int = 4) -> nn.Module:
    """Build EfficientNet-B4 with custom classifier head."""
    model = efficientnet_b4(weights=EfficientNet_B4_Weights.IMAGENET1K_V1)

    # Replace classifier
    num_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(
        nn.Dropout(p=0.4, inplace=True),
        nn.Linear(num_features, num_classes),
    )
    return model


def freeze_backbone(model: nn.Module):
    """Freeze all layers except the classifier head."""
    for param in model.parameters():
        param.requires_grad = False
    for param in model.classifier.parameters():
        param.requires_grad = True
    print("🔒 Backbone frozen — training classifier head only")


def unfreeze_top_layers(model: nn.Module, num_blocks: int = 3):
    """Unfreeze the last N feature blocks for fine-tuning."""
    # EfficientNet features: [stem, 8 MBConv blocks, top conv]
    # Unfreeze: top conv + last num_blocks MBConv blocks
    for param in model.parameters():
        param.requires_grad = False

    # Unfreeze top conv (features[-1])
    for param in model.features[-1].parameters():
        param.requires_grad = True

    # Unfreeze last num_blocks MBConv blocks
    for i in range(1, num_blocks + 1):
        for param in model.features[-1 - i].parameters():
            param.requires_grad = True

    # Always unfreeze classifier
    for param in model.classifier.parameters():
        param.requires_grad = True

    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    print(f"🔓 Unfrozen top {num_blocks} blocks — {trainable:,}/{total:,} params trainable")


def train_one_epoch(
    model, loader, optimizer, criterion, device, scaler=None
) -> tuple[float, float]:
    model.train()
    total_loss, correct, total = 0.0, 0, 0

    pbar = tqdm(loader, desc="  Train", leave=False, ncols=90)
    for images, labels in pbar:
        images, labels = images.to(device), labels.to(device)
        optimizer.zero_grad()

        if scaler is not None:
            with torch.cuda.amp.autocast():
                outputs = model(images)
                loss = criterion(outputs, labels)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
        else:
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

        total_loss += loss.item() * images.size(0)
        _, predicted = outputs.max(1)
        correct += predicted.eq(labels).sum().item()
        total += images.size(0)

        pbar.set_postfix(loss=f"{loss.item():.4f}", acc=f"{100*correct/total:.1f}%")

    return total_loss / total, correct / total


@torch.no_grad()
def validate_one_epoch(model, loader, criterion, device) -> tuple[float, float]:
    model.eval()
    total_loss, correct, total = 0.0, 0, 0

    for images, labels in loader:
        images, labels = images.to(device), labels.to(device)
        outputs = model(images)
        loss = criterion(outputs, labels)

        total_loss += loss.item() * images.size(0)
        _, predicted = outputs.max(1)
        correct += predicted.eq(labels).sum().item()
        total += images.size(0)

    return total_loss / total, correct / total


def train(args):
    device = get_device()
    print(f"\n🖥️  Training on: {device}")
    if device.type == "cuda":
        print(f"   GPU: {torch.cuda.get_device_name(0)}")
    elif device.type == "mps":
        print(f"   Apple Silicon MPS backend")

    # ── Data ─────────────────────────────────────────────────────────────────
    print("\n📂 Loading dataset...")
    train_loader, val_loader, test_loader, class_weights = get_dataloaders(
        args.data_dir,
        batch_size=args.batch_size,
        num_workers=args.num_workers,
    )

    # ── Model ─────────────────────────────────────────────────────────────────
    print("\n🧠 Building EfficientNet-B4...")
    model = build_model(num_classes=4).to(device)

    # ── Loss with class weights ───────────────────────────────────────────────
    criterion = nn.CrossEntropyLoss(weight=class_weights.to(device))

    # ── Mixed precision (CUDA only) ───────────────────────────────────────────
    scaler = torch.amp.GradScaler('cuda') if device.type == "cuda" else None

    # ── Phase 1: Warmup — train head only ────────────────────────────────────
    freeze_backbone(model)
    optimizer = optim.AdamW(
        filter(lambda p: p.requires_grad, model.parameters()),
        lr=args.warmup_lr, weight_decay=1e-4
    )
    warmup_scheduler = LinearLR(optimizer, start_factor=0.3, total_iters=args.warmup_epochs)

    history = {"train_loss": [], "train_acc": [], "val_loss": [], "val_acc": []}
    best_val_acc = 0.0
    patience_counter = 0
    weights_dir = Path(args.weights_dir)
    weights_dir.mkdir(parents=True, exist_ok=True)
    best_model_path = str(weights_dir / "efficientnet_b4_brain_tumor.pth")

    print(f"\n{'='*60}")
    print(f"  Phase 1: Warmup ({args.warmup_epochs} epochs, head only)")
    print(f"{'='*60}")

    for epoch in range(1, args.warmup_epochs + 1):
        t0 = time.time()
        train_loss, train_acc = train_one_epoch(model, train_loader, optimizer, criterion, device, scaler)
        val_loss, val_acc = validate_one_epoch(model, val_loader, criterion, device)
        warmup_scheduler.step()

        history["train_loss"].append(train_loss)
        history["train_acc"].append(train_acc)
        history["val_loss"].append(val_loss)
        history["val_acc"].append(val_acc)

        print(
            f"  Epoch {epoch:3d}/{args.warmup_epochs} | "
            f"Train: loss={train_loss:.4f} acc={train_acc*100:.2f}% | "
            f"Val: loss={val_loss:.4f} acc={val_acc*100:.2f}% | "
            f"{time.time()-t0:.1f}s"
        )

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save(model.state_dict(), best_model_path)
            print(f"  ✅ Best model saved! Val Acc: {val_acc*100:.2f}%")

    # ── Phase 2: Fine-tuning — unfreeze top layers ────────────────────────────
    unfreeze_top_layers(model, num_blocks=3)
    optimizer = optim.AdamW(
        filter(lambda p: p.requires_grad, model.parameters()),
        lr=args.finetune_lr, weight_decay=1e-4
    )
    n_finetune = args.epochs - args.warmup_epochs
    scheduler = CosineAnnealingLR(optimizer, T_max=n_finetune, eta_min=1e-6)

    print(f"\n{'='*60}")
    print(f"  Phase 2: Fine-tuning ({n_finetune} epochs, top layers)")
    print(f"{'='*60}")

    for epoch in range(args.warmup_epochs + 1, args.epochs + 1):
        t0 = time.time()
        train_loss, train_acc = train_one_epoch(model, train_loader, optimizer, criterion, device, scaler)
        val_loss, val_acc = validate_one_epoch(model, val_loader, criterion, device)
        scheduler.step()

        history["train_loss"].append(train_loss)
        history["train_acc"].append(train_acc)
        history["val_loss"].append(val_loss)
        history["val_acc"].append(val_acc)

        improved = "✅" if val_acc > best_val_acc else "  "
        print(
            f"  {improved} Epoch {epoch:3d}/{args.epochs} | "
            f"Train: loss={train_loss:.4f} acc={train_acc*100:.2f}% | "
            f"Val: loss={val_loss:.4f} acc={val_acc*100:.2f}% | "
            f"LR={scheduler.get_last_lr()[0]:.2e} | {time.time()-t0:.1f}s"
        )

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            patience_counter = 0
            torch.save(model.state_dict(), best_model_path)
            print(f"     🏆 New best! Val Acc: {val_acc*100:.2f}%")
        else:
            patience_counter += 1
            if patience_counter >= args.patience:
                print(f"\n⏹️  Early stopping at epoch {epoch} (patience={args.patience})")
                break

    # ── Final Evaluation ──────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  Loading best model for final test evaluation...")
    print(f"{'='*60}")
    model.load_state_dict(torch.load(best_model_path, map_location=device))
    evaluate_model(model, test_loader, device, CLASS_LABELS)
    plot_training_history(history, save_path=str(weights_dir / "training_history.png"))

    print(f"\n🎉 Training complete!")
    print(f"   Best Val Accuracy: {best_val_acc*100:.2f}%")
    print(f"   Model saved to:    {best_model_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train EfficientNet-B4 for Brain Tumor Classification")
    parser.add_argument("--data_dir", type=str, default="ml/data", help="Path to dataset root")
    parser.add_argument("--weights_dir", type=str, default="weights", help="Where to save model weights")
    parser.add_argument("--epochs", type=int, default=30, help="Total training epochs")
    parser.add_argument("--warmup_epochs", type=int, default=5, help="Warmup epochs (head only)")
    parser.add_argument("--batch_size", type=int, default=32, help="Batch size")
    parser.add_argument("--warmup_lr", type=float, default=1e-3, help="Learning rate for warmup phase")
    parser.add_argument("--finetune_lr", type=float, default=1e-4, help="Learning rate for fine-tuning")
    parser.add_argument("--patience", type=int, default=10, help="Early stopping patience")
    parser.add_argument("--num_workers", type=int, default=4, help="DataLoader workers")
    args = parser.parse_args()
    train(args)
