from __future__ import annotations

from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support

from .config import CLASS_NAMES_ZH


def compute_metrics(y_true: list[int] | np.ndarray, y_pred: list[int] | np.ndarray) -> dict:
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true,
        y_pred,
        labels=list(range(len(CLASS_NAMES_ZH))),
        average="macro",
        zero_division=0,
    )
    weighted_precision, weighted_recall, weighted_f1, _ = precision_recall_fscore_support(
        y_true,
        y_pred,
        labels=list(range(len(CLASS_NAMES_ZH))),
        average="weighted",
        zero_division=0,
    )
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_precision": float(precision),
        "macro_recall": float(recall),
        "macro_f1": float(f1),
        "weighted_precision": float(weighted_precision),
        "weighted_recall": float(weighted_recall),
        "weighted_f1": float(weighted_f1),
    }


def save_classification_report(y_true: list[int], y_pred: list[int], output_path: str | Path) -> None:
    text = classification_report(
        y_true,
        y_pred,
        labels=list(range(len(CLASS_NAMES_ZH))),
        target_names=CLASS_NAMES_ZH,
        digits=4,
        zero_division=0,
    )
    Path(output_path).write_text(text, encoding="utf-8")


def build_confusion_matrix(y_true: list[int], y_pred: list[int]) -> np.ndarray:
    return confusion_matrix(y_true, y_pred, labels=list(range(len(CLASS_NAMES_ZH))))

