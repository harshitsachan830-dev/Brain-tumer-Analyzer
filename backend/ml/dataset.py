"""
Dataset class and augmentation pipeline for Brain Tumor MRI Dataset.

Expected directory structure:
    data/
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

Download dataset from:
https://www.kaggle.com/datasets/masoudnickparvar/brain-tumor-mri-dataset
"""
import os
from pathlib import Path
from typing import Tuple, Optional

import numpy as np
from PIL import Image
import torch
from torch.utils.data import Dataset, DataLoader, random_split
import torchvision.transforms as transforms

CLASS_LABELS = ["glioma", "meningioma", "notumor", "pituitary"]
CLASS_TO_IDX = {cls: i for i, cls in enumerate(CLASS_LABELS)}

# ── Image size for EfficientNet-B4 ──────────────────────────────────────────
IMG_SIZE = 380

# ── Training augmentation (aggressive to prevent overfitting) ────────────────
TRAIN_TRANSFORM = transforms.Compose([
    transforms.Resize((IMG_SIZE + 20, IMG_SIZE + 20)),
    transforms.RandomCrop(IMG_SIZE),
    transforms.RandomHorizontalFlip(p=0.5),
    transforms.RandomVerticalFlip(p=0.1),
    transforms.RandomRotation(degrees=15),
    transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.1),
    transforms.RandomGrayscale(p=0.05),
    transforms.GaussianBlur(kernel_size=3, sigma=(0.1, 1.0)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406],
                         std=[0.229, 0.224, 0.225]),
    transforms.RandomErasing(p=0.1, scale=(0.02, 0.1)),
])

# ── Validation / Test — no augmentation ─────────────────────────────────────
VAL_TRANSFORM = transforms.Compose([
    transforms.Resize((IMG_SIZE, IMG_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406],
                         std=[0.229, 0.224, 0.225]),
])


class BrainTumorDataset(Dataset):
    """
    Custom dataset for the Kaggle Brain Tumor MRI Dataset.
    Supports both the Training and Testing splits.
    """

    def __init__(self, root_dir: str, split: str = "Training", transform=None):
        """
        Args:
            root_dir: Path to the dataset root (contains Training/ and Testing/)
            split: 'Training' or 'Testing'
            transform: torchvision transform pipeline
        """
        self.root_dir = Path(root_dir) / split
        self.transform = transform
        self.samples = []
        self.class_counts = {cls: 0 for cls in CLASS_LABELS}

        if not self.root_dir.exists():
            raise FileNotFoundError(
                f"Dataset directory not found: {self.root_dir}\n"
                f"Please download the dataset from:\n"
                f"https://www.kaggle.com/datasets/masoudnickparvar/brain-tumor-mri-dataset\n"
                f"and place it in: {Path(root_dir)}"
            )

        for class_name in CLASS_LABELS:
            class_dir = self.root_dir / class_name
            if not class_dir.exists():
                print(f"⚠️  Class directory not found: {class_dir}")
                continue

            for img_file in class_dir.iterdir():
                if img_file.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp", ".tiff"}:
                    self.samples.append((str(img_file), CLASS_TO_IDX[class_name]))
                    self.class_counts[class_name] += 1

        print(f"\n📊 {split} Dataset: {len(self.samples)} images")
        for cls, count in self.class_counts.items():
            print(f"   {cls:15s}: {count} images")

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, int]:
        img_path, label = self.samples[idx]
        image = Image.open(img_path).convert("RGB")

        if self.transform:
            image = self.transform(image)

        return image, label

    def compute_class_weights(self) -> torch.Tensor:
        """Compute inverse-frequency class weights for weighted loss."""
        counts = np.array([self.class_counts[cls] for cls in CLASS_LABELS], dtype=np.float32)
        weights = 1.0 / (counts / counts.sum())
        weights = weights / weights.sum() * len(CLASS_LABELS)
        return torch.tensor(weights, dtype=torch.float32)


def get_dataloaders(
    data_dir: str,
    batch_size: int = 32,
    val_split: float = 0.15,
    num_workers: int = 4,
) -> Tuple[DataLoader, DataLoader, DataLoader]:
    """
    Build train, validation, and test DataLoaders.

    Args:
        data_dir: Path to dataset root
        batch_size: Batch size for training
        val_split: Fraction of training data to use for validation
        num_workers: DataLoader worker processes

    Returns:
        (train_loader, val_loader, test_loader)
    """
    # Load full training set without transform first
    full_train = BrainTumorDataset(data_dir, split="Training", transform=None)

    # Split into train/val
    n_val = int(len(full_train) * val_split)
    n_train = len(full_train) - n_val
    train_subset, val_subset = random_split(
        full_train, [n_train, n_val],
        generator=torch.Generator().manual_seed(42)
    )

    # Apply transforms via wrapper
    class TransformSubset(Dataset):
        def __init__(self, subset, transform):
            self.subset = subset
            self.transform = transform

        def __len__(self):
            return len(self.subset)

        def __getitem__(self, idx):
            img_path, label = self.subset.dataset.samples[self.subset.indices[idx]]
            image = Image.open(img_path).convert("RGB")
            if self.transform:
                image = self.transform(image)
            return image, label

    train_ds = TransformSubset(train_subset, TRAIN_TRANSFORM)
    val_ds = TransformSubset(val_subset, VAL_TRANSFORM)
    test_ds = BrainTumorDataset(data_dir, split="Testing", transform=VAL_TRANSFORM)

    train_loader = DataLoader(
        train_ds, batch_size=batch_size, shuffle=True,
        num_workers=num_workers, pin_memory=True
    )
    val_loader = DataLoader(
        val_ds, batch_size=batch_size, shuffle=False,
        num_workers=num_workers, pin_memory=True
    )
    test_loader = DataLoader(
        test_ds, batch_size=batch_size, shuffle=False,
        num_workers=num_workers, pin_memory=True
    )

    return train_loader, val_loader, test_loader, full_train.compute_class_weights()
