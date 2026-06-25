from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from .config import CLASS_NAMES_ZH
from .dataset import FER2013CsvDataset, FER2013ImageFolderDataset, build_transforms
from .metrics import build_confusion_matrix, compute_metrics, save_classification_report
from .models import build_model
from .predict import SUPPORTED_TTA, predict_logits
from .visualize import plot_confusion_matrix


def parse_weighted_checkpoint(value: str) -> tuple[Path, float]:
    if "::" not in value:
        return Path(value), 1.0
    path, weight = value.rsplit("::", 1)
    return Path(path), float(weight)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate a weighted checkpoint ensemble.")
    data_group = parser.add_mutually_exclusive_group(required=True)
    data_group.add_argument("--csv")
    data_group.add_argument("--data-dir")
    parser.add_argument(
        "--checkpoint",
        action="append",
        required=True,
        help="Checkpoint path, optionally suffixed with ::weight. Repeat for multiple models.",
    )
    parser.add_argument("--split", choices=["val", "test"], default="test")
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--tta", choices=SUPPORTED_TTA, default="hflip")
    parser.add_argument("--out-dir", default=None)
    parser.add_argument("--val-ratio", type=float, default=0.2)
    return parser.parse_args()


def load_ensemble(checkpoints: list[str], device: torch.device) -> tuple[list[nn.Module], list[float], int]:
    models: list[nn.Module] = []
    weights: list[float] = []
    image_size: int | None = None

    for item in checkpoints:
        path, weight = parse_weighted_checkpoint(item)
        checkpoint = torch.load(path, map_location=device)
        arch = checkpoint.get("arch", "resnet18")
        checkpoint_image_size = int(checkpoint.get("image_size", 224))
        if image_size is None:
            image_size = checkpoint_image_size
        elif image_size != checkpoint_image_size:
            raise ValueError("All checkpoints must use the same image_size.")

        model = build_model(arch, pretrained=False).to(device)
        model.load_state_dict(checkpoint["state_dict"])
        model.eval()
        models.append(model)
        weights.append(weight)

    total_weight = sum(weights)
    if total_weight <= 0.0:
        raise ValueError("Ensemble weights must sum to a positive value.")
    weights = [weight / total_weight for weight in weights]
    return models, weights, image_size or 224


@torch.inference_mode()
def run_ensemble_epoch(
    models: list[nn.Module],
    weights: list[float],
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    tta: str,
) -> tuple[float, float, list[int], list[int]]:
    total_loss = 0.0
    total_correct = 0
    total_count = 0
    all_true: list[int] = []
    all_pred: list[int] = []

    for images, targets in loader:
        images = images.to(device)
        targets = targets.to(device)
        logits = None
        for model, weight in zip(models, weights):
            model_logits = predict_logits(model, images, tta=tta)
            logits = model_logits * weight if logits is None else logits + model_logits * weight
        if logits is None:
            raise RuntimeError("No models loaded.")
        loss = criterion(logits, targets)
        preds = logits.argmax(dim=1)

        total_loss += loss.item() * images.size(0)
        total_correct += (preds == targets).sum().item()
        total_count += images.size(0)
        all_true.extend(targets.detach().cpu().tolist())
        all_pred.extend(preds.detach().cpu().tolist())

    return total_loss / total_count, total_correct / total_count, all_true, all_pred


def main() -> None:
    args = parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    models, weights, image_size = load_ensemble(args.checkpoint, device)

    _, eval_tfms = build_transforms(image_size=image_size, augment=False)
    if args.csv:
        dataset = FER2013CsvDataset(args.csv, split=args.split, transform=eval_tfms)
    else:
        dataset = FER2013ImageFolderDataset(args.data_dir, split=args.split, transform=eval_tfms, val_ratio=args.val_ratio)
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)

    criterion = nn.CrossEntropyLoss()
    loss, acc, y_true, y_pred = run_ensemble_epoch(models, weights, loader, criterion, device, args.tta)
    metrics = compute_metrics(y_true, y_pred)
    metrics["loss"] = float(loss)
    metrics["accuracy_direct"] = float(acc)
    metrics["tta"] = args.tta
    metrics["weights"] = weights
    metrics["checkpoints"] = args.checkpoint

    if args.out_dir:
        out_dir = Path(args.out_dir)
    else:
        tag = "_".join(f"{weight:.2f}".replace(".", "p") for weight in weights)
        out_dir = Path("outputs") / f"ensemble_{args.split}_{args.tta}_{tag}"
    out_dir.mkdir(parents=True, exist_ok=True)

    cm = build_confusion_matrix(y_true, y_pred)
    plot_confusion_matrix(cm, out_dir / "confusion_matrix.png", normalize=True)
    save_classification_report(y_true, y_pred, out_dir / "classification_report.txt")
    (out_dir / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Device: {device}")
    print(f"Classes: {CLASS_NAMES_ZH}")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(f"Saved ensemble artifacts to: {out_dir}")


if __name__ == "__main__":
    main()
