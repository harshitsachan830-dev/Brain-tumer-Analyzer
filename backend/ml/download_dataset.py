#!/usr/bin/env python3
"""
Automated dataset downloader for Brain Tumor MRI Dataset.

Option 1: Kaggle API (automatic)
Option 2: Manual download instructions

Run this from: backend/
    source venv/bin/activate
    python3 ml/download_dataset.py
"""
import os
import sys
import json
import zipfile
from pathlib import Path


DATA_DIR = Path("ml/data")
KAGGLE_DATASET = "masoudnickparvar/brain-tumor-mri-dataset"


def check_already_downloaded():
    """Return True if dataset already exists."""
    required = [
        DATA_DIR / "Training" / "glioma",
        DATA_DIR / "Training" / "meningioma",
        DATA_DIR / "Training" / "notumor",
        DATA_DIR / "Training" / "pituitary",
    ]
    exists = all(p.exists() and any(p.iterdir()) for p in required)
    if exists:
        total = sum(1 for p in required for _ in p.iterdir())
        print(f"✅ Dataset already exists! Found ~{total} training images in {DATA_DIR}")
    return exists


def try_kaggle_download():
    """Attempt to download via Kaggle API."""
    try:
        import kaggle  # noqa
    except ImportError:
        print("📦 Installing kaggle...")
        os.system(f"{sys.executable} -m pip install kaggle -q")
        try:
            import kaggle  # noqa
        except ImportError:
            return False

    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    if not kaggle_json.exists():
        return False

    print(f"🔑 Kaggle credentials found!")
    print(f"📥 Downloading dataset: {KAGGLE_DATASET} ...")
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    ret = os.system(
        f"kaggle datasets download -d {KAGGLE_DATASET} -p {DATA_DIR} --unzip"
    )
    return ret == 0


def rename_notumor_folder():
    """Some versions of the dataset use 'no_tumor' — normalize to 'notumor'."""
    for split in ["Training", "Testing"]:
        base = DATA_DIR / split
        for variant in ["no_tumor", "No Tumor", "NoTumor"]:
            old = base / variant
            new = base / "notumor"
            if old.exists() and not new.exists():
                old.rename(new)
                print(f"  ↪ Renamed {old.name} → notumor")


def count_images():
    classes = ["glioma", "meningioma", "notumor", "pituitary"]
    for split in ["Training", "Testing"]:
        total = 0
        print(f"\n  {split}:")
        for cls in classes:
            folder = DATA_DIR / split / cls
            count = len(list(folder.glob("*"))) if folder.exists() else 0
            total += count
            print(f"    {cls:15s}: {count} images")
        print(f"    {'TOTAL':15s}: {total} images")


def print_manual_instructions():
    print("""
╔══════════════════════════════════════════════════════════════╗
║          MANUAL DATASET DOWNLOAD INSTRUCTIONS               ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  1. Go to this URL in your browser:                          ║
║     https://www.kaggle.com/datasets/masoudnickparvar/        ║
║            brain-tumor-mri-dataset                           ║
║                                                              ║
║  2. Click the Download button (you need a free Kaggle acct)  ║
║                                                              ║
║  3. Extract the ZIP file                                     ║
║                                                              ║
║  4. Copy the extracted folder so the structure looks like:   ║
║                                                              ║
║     backend/ml/data/                                         ║
║       ├── Training/                                          ║
║       │   ├── glioma/        (~1000 images)                  ║
║       │   ├── meningioma/    (~1000 images)                  ║
║       │   ├── notumor/       (~1500 images)                  ║
║       │   └── pituitary/     (~1000 images)                  ║
║       └── Testing/                                           ║
║           ├── glioma/                                        ║
║           ├── meningioma/                                    ║
║           ├── notumor/                                       ║
║           └── pituitary/                                     ║
║                                                              ║
║  5. Then run: python3 ml/train.py                            ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝

  Alternative: Set up Kaggle API key for automatic download:
  ─────────────────────────────────────────────────────────
  1. Go to https://www.kaggle.com/settings/account
  2. Click "Create New Token" → downloads kaggle.json
  3. Place it at: ~/.kaggle/kaggle.json
  4. Run this script again: python3 ml/download_dataset.py
""")


def setup_kaggle_api():
    """Interactive Kaggle API key setup."""
    print("\n🔑 Let's set up your Kaggle API key.")
    print("   (Get it from: https://www.kaggle.com/settings/account → Create New Token)\n")

    username = input("   Enter your Kaggle username: ").strip()
    key = input("   Enter your Kaggle API key: ").strip()

    if not username or not key:
        print("❌ Username or key is empty. Skipping.")
        return False

    kaggle_dir = Path.home() / ".kaggle"
    kaggle_dir.mkdir(exist_ok=True)
    kaggle_json = kaggle_dir / "kaggle.json"
    kaggle_json.write_text(json.dumps({"username": username, "key": key}))
    kaggle_json.chmod(0o600)
    print(f"✅ Saved to {kaggle_json}")
    return True


if __name__ == "__main__":
    print("\n🧠 Brain Tumor MRI Dataset Setup\n" + "─" * 40)

    if check_already_downloaded():
        count_images()
        print("\n✅ Dataset is ready! Now run:")
        print("   python3 ml/train.py --data_dir ml/data --epochs 30")
        sys.exit(0)

    print("📦 Dataset not found. Attempting download...\n")

    # Try Kaggle API
    if not try_kaggle_download():
        print("❌ Kaggle API not configured.\n")

        try:
            answer = input("Would you like to enter your Kaggle credentials now? (y/n): ").strip().lower()
            if answer == 'y':
                if setup_kaggle_api():
                    try_kaggle_download()
        except (EOFError, KeyboardInterrupt):
            pass

    if check_already_downloaded():
        rename_notumor_folder()
        count_images()
        print("\n✅ Dataset ready! Now run:")
        print("   python3 ml/train.py --data_dir ml/data --epochs 30\n")
    else:
        rename_notumor_folder()
        print_manual_instructions()
