from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


FER2013_TO_5CLASS = {
    3: 0,  # Happy
    4: 1,  # Sad
    0: 2,  # Angry
    5: 3,  # Surprise
    6: 4,  # Neutral
}

CLASS_NAMES_EN = ["happy", "sad", "angry", "surprise", "neutral"]
CLASS_NAMES_ZH = ["快乐", "悲伤", "愤怒", "惊讶", "中性"]
NUM_CLASSES = len(CLASS_NAMES_EN)


@dataclass(frozen=True)
class TrainConfig:
    image_size: int = 224
    batch_size: int = 128
    epochs: int = 20
    lr: float = 3e-4
    weight_decay: float = 1e-4
    num_workers: int = 2
    seed: int = 42
    output_root: Path = Path("outputs")

