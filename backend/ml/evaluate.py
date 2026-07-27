"""
Model evaluation utilities.
Generates classification report, confusion matrix, and training history plot.
"""
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import torch
from sklearn.metrics import (
    classification_report, confusion_matrix,
    roc_auc_score, accuracy_score
)
from tqdm import tqdm
from typing import List

CLASS_DISPLAY = {
    "glioma": "Glioma",
    "meningioma": "Meningioma",
    "notumor": "No Tumor",
    "pituitary": "Pituitary",
}


@torch.no_grad()
def evaluate_model(model, loader, device, class_labels: List[str]) -> dict:
    """
    Run model on test set and print full evaluation report.

    Returns:
        dict with accuracy, macro_f1, per_class metrics
    """
    model.eval()
    all_preds, all_labels, all_probs = [], [], []

    for images, labels in tqdm(loader, desc="Evaluating", ncols=80):
        images = images.to(device)
        outputs = model(images)
        probs = torch.softmax(outputs, dim=1).cpu().numpy()
        preds = probs.argmax(axis=1)

        all_preds.extend(preds)
        all_labels.extend(labels.numpy())
        all_probs.extend(probs)

    all_preds = np.array(all_preds)
    all_labels = np.array(all_labels)
    all_probs = np.array(all_probs)

    # ── Accuracy ──────────────────────────────────────────────────────────
    accuracy = accuracy_score(all_labels, all_preds)

    # ── Classification Report ─────────────────────────────────────────────
    display_names = [CLASS_DISPLAY.get(c, c) for c in class_labels]
    report = classification_report(
        all_labels, all_preds, target_names=display_names
    )

    print(f"\n{'='*55}")
    print(f"  Test Results")
    print(f"{'='*55}")
    print(f"  Accuracy: {accuracy*100:.2f}%\n")
    print(report)

    # ── ROC-AUC (one-vs-rest) ─────────────────────────────────────────────
    try:
        auc = roc_auc_score(
            np.eye(len(class_labels))[all_labels],
            all_probs, multi_class="ovr", average="macro"
        )
        print(f"  Macro AUC-ROC: {auc:.4f}")
    except Exception:
        auc = None

    # ── Confusion Matrix Plot ─────────────────────────────────────────────
    cm = confusion_matrix(all_labels, all_preds)
    _plot_confusion_matrix(cm, display_names)

    return {
        "accuracy": accuracy,
        "roc_auc": auc,
        "confusion_matrix": cm.tolist(),
    }


def _plot_confusion_matrix(cm: np.ndarray, class_names: List[str]):
    """Plot and save confusion matrix."""
    fig, ax = plt.subplots(figsize=(8, 6))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    ax.figure.colorbar(im, ax=ax)

    ax.set(
        xticks=np.arange(cm.shape[1]),
        yticks=np.arange(cm.shape[0]),
        xticklabels=class_names,
        yticklabels=class_names,
        title="Confusion Matrix (Test Set)",
        ylabel="True Label",
        xlabel="Predicted Label",
    )
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")

    thresh = cm.max() / 2.0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(
                j, i, f"{cm[i,j]}",
                ha="center", va="center",
                color="white" if cm[i, j] > thresh else "black",
                fontsize=12, fontweight="bold",
            )

    plt.tight_layout()
    plt.savefig("weights/confusion_matrix.png", dpi=150)
    plt.close()
    print("  📊 Confusion matrix saved to weights/confusion_matrix.png")


def plot_training_history(history: dict, save_path: str = "weights/training_history.png"):
    """Plot training and validation loss/accuracy curves."""
    epochs = range(1, len(history["train_loss"]) + 1)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle("EfficientNet-B4 — Training History", fontsize=14, fontweight="bold")

    # Loss
    ax1.plot(epochs, history["train_loss"], "b-o", label="Train Loss", markersize=3)
    ax1.plot(epochs, history["val_loss"], "r-o", label="Val Loss", markersize=3)
    ax1.set_xlabel("Epoch")
    ax1.set_ylabel("Loss")
    ax1.set_title("Loss Curve")
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # Accuracy
    train_acc_pct = [a * 100 for a in history["train_acc"]]
    val_acc_pct = [a * 100 for a in history["val_acc"]]
    ax2.plot(epochs, train_acc_pct, "b-o", label="Train Acc", markersize=3)
    ax2.plot(epochs, val_acc_pct, "r-o", label="Val Acc", markersize=3)
    ax2.set_xlabel("Epoch")
    ax2.set_ylabel("Accuracy (%)")
    ax2.set_title("Accuracy Curve")
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    ax2.set_ylim(0, 105)

    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close()
    print(f"  📈 Training history saved to {save_path}")
