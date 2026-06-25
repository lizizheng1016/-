from __future__ import annotations

from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
import torch
from PIL import Image
from torch.utils.data import Dataset
from torchvision import transforms

from .config import FER2013_TO_5CLASS


USAGE_TO_SPLIT = {
    "Training": "train",
    "PublicTest": "val",
    "PrivateTest": "test",
}

FOLDER_TO_5CLASS = {
    "happy": 0,
    "sad": 1,
    "angry": 2,
    "surprise": 3,
    "neutral": 4,
}

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


class FER2013CsvDataset(Dataset):
    """Dataset for the standard Kaggle FER2013 CSV format."""

    def __init__(
        self,
        csv_path: str | Path,
        split: str,
        transform: Callable | None = None,
    ) -> None:
        self.csv_path = Path(csv_path)
        if not self.csv_path.exists():
            raise FileNotFoundError(f"FER2013 CSV not found: {self.csv_path}")
        if split not in {"train", "val", "test"}:
            raise ValueError("split must be one of: train, val, test")

        df = pd.read_csv(self.csv_path)
        required = {"emotion", "pixels", "Usage"}
        missing = required.difference(df.columns)
        if missing:
            raise ValueError(f"CSV missing required columns: {sorted(missing)}")

        df = df[df["emotion"].isin(FER2013_TO_5CLASS.keys())].copy()
        df["target"] = df["emotion"].map(FER2013_TO_5CLASS).astype(int)
        df["split"] = df["Usage"].map(USAGE_TO_SPLIT)
        self.df = df[df["split"] == split].reset_index(drop=True)
        if self.df.empty:
            raise ValueError(f"No rows found for split={split}")
        self.transform = transform
        self.targets = self.df["target"].tolist()

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, int]:
        row = self.df.iloc[index]
        pixels = np.fromstring(row["pixels"], dtype=np.uint8, sep=" ")
        if pixels.size != 48 * 48:
            raise ValueError(f"Bad pixel count at row {index}: {pixels.size}")
        image = pixels.reshape(48, 48)
        image = Image.fromarray(image, mode="L").convert("RGB")
        if self.transform is not None:
            image = self.transform(image)
        return image, int(row["target"])


class FER2013ImageFolderDataset(Dataset):
    """Dataset for FER2013 extracted as data/train/class and data/test/class folders."""

    def __init__(
        self,
        data_dir: str | Path,
        split: str,
        transform: Callable | None = None,
        val_ratio: float = 0.2,
        seed: int = 42,
    ) -> None:
        self.data_dir = Path(data_dir)
        if split not in {"train", "val", "test"}:
            raise ValueError("split must be one of: train, val, test")
        if not (self.data_dir / "train").exists() or not (self.data_dir / "test").exists():
            raise FileNotFoundError("Image folder dataset must contain data_dir/train and data_dir/test")
        if not 0.0 < val_ratio < 0.5:
            raise ValueError("val_ratio must be between 0 and 0.5")

        self.transform = transform
        self.samples: list[tuple[Path, int]] = []
        rng = np.random.default_rng(seed)

        if split in {"train", "val"}:
            for folder_name, target in FOLDER_TO_5CLASS.items():
                folder = self.data_dir / "train" / folder_name
                files = self._list_images(folder)
                order = rng.permutation(len(files))
                val_count = max(1, int(round(len(files) * val_ratio)))
                selected = order[val_count:] if split == "train" else order[:val_count]
                self.samples.extend((files[int(i)], target) for i in selected)
        else:
            for folder_name, target in FOLDER_TO_5CLASS.items():
                folder = self.data_dir / "test" / folder_name
                self.samples.extend((path, target) for path in self._list_images(folder))

        self.samples.sort(key=lambda item: str(item[0]))
        if not self.samples:
            raise ValueError(f"No image samples found for split={split}")
        self.targets = [target for _, target in self.samples]

    @staticmethod
    def _list_images(folder: Path) -> list[Path]:
        if not folder.exists():
            raise FileNotFoundError(f"Missing class folder: {folder}")
        return sorted(path for path in folder.iterdir() if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS)

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, int]:
        path, target = self.samples[index]
        image = Image.open(path).convert("RGB")
        if self.transform is not None:
            image = self.transform(image)
        return image, target


def build_transforms(
    image_size: int = 224,
    augment: bool = False,
    strong_augment: bool = False,
) -> tuple[transforms.Compose, transforms.Compose]:
    normalize = transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    train_steps: list[Callable] = [
        transforms.Resize((image_size, image_size)),
    ]
    if strong_augment:
        train_steps.extend(
            [
                transforms.RandomHorizontalFlip(p=0.5),
                transforms.RandomApply([transforms.RandomRotation(degrees=15)], p=0.7),
                transforms.RandomAffine(degrees=0, translate=(0.1, 0.1), scale=(0.9, 1.12), shear=4),
                transforms.RandomPerspective(distortion_scale=0.12, p=0.2),
                transforms.ColorJitter(brightness=0.2, contrast=0.2),
                transforms.RandomGrayscale(p=0.08),
            ]
        )
    elif augment:
        train_steps.extend(
            [
                transforms.RandomHorizontalFlip(p=0.5),
                transforms.RandomRotation(degrees=12),
                transforms.RandomAffine(degrees=0, translate=(0.08, 0.08), scale=(0.92, 1.08)),
                transforms.ColorJitter(brightness=0.15, contrast=0.15),
            ]
        )
    train_steps.extend([transforms.ToTensor(), normalize])
    eval_steps = [
        transforms.Resize((image_size, image_size)),
        transforms.ToTensor(),
        normalize,
    ]
    return transforms.Compose(train_steps), transforms.Compose(eval_steps)


def compute_class_weights(targets: list[int], num_classes: int) -> torch.Tensor:
    counts = np.bincount(targets, minlength=num_classes).astype(np.float32)
    counts = np.maximum(counts, 1.0)
    weights = counts.sum() / (num_classes * counts)
    return torch.tensor(weights, dtype=torch.float32)
