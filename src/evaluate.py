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
from .models import SUPPORTED_ARCHES, build_model
from .train import run_epoch
from .visualize import plot_confusion_matrix


def forward_with_tta(model: nn.Module, images: torch.Tensor, tta: str) -> torch.Tensor:
    if tta == "none":
        return model(images)

    logits = model(images)
    if tta == "hflip":
        logits = logits + model(torch.flip(images, dims=[3]))
        logits = logits / 2.0
    elif tta == "fourcrop":
        resized = torch.nn.functional.interpolate(
            images,
            scale_factor=1.08,
            mode="bilinear",
            align_corners=False,
            recompute_scale_factor=False,
        )
        top = (resized.size(2) - images.size(2)) // 2
        left = (resized.size(3) - images.size(3)) // 2
        cropped = resized[:, :, top : top + images.size(2), left : left + images.size(3)]
        logits = logits + model(torch.flip(images, dims=[3]))
        logits = logits + model(cropped)
        logits = logits + model(torch.flip(cropped, dims=[3]))
        logits = logits / 4.0
    else:
        raise ValueError("tta must be one of: none, hflip, fourcrop")
    return logits


@torch.inference_mode()
def run_eval_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    tta: str = "none",
) -> tuple[float, float, list[int], list[int]]:
    model.eval()
    total_loss = 0.0
    total_correct = 0
    total_count = 0
    all_true: list[int] = []
    all_pred: list[int] = []

    for images, targets in loader:
        images = images.to(device)
        targets = targets.to(device)
        logits = forward_with_tta(model, images, tta=tta)
        loss = criterion(logits, targets)
        preds = logits.argmax(dim=1)

        total_loss += loss.item() * images.size(0)
        total_correct += (preds == targets).sum().item()
        total_count += images.size(0)
        all_true.extend(targets.detach().cpu().tolist())
        all_pred.extend(preds.detach().cpu().tolist())

    return total_loss / total_count, total_correct / total_count, all_true, all_pred


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate a FER2013 checkpoint.")
    data_group = parser.add_mutually_exclusive_group(required=True)
    data_group.add_argument("--csv")
    data_group.add_argument("--data-dir")
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--arch", choices=SUPPORTED_ARCHES, default=None)
    parser.add_argument("--split", choices=["val", "test"], default="test")
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--image-size", type=int, default=224)
    parser.add_argument("--num-workers", type=int, default=2)
    parser.add_argument("--out-dir", default=None)
    parser.add_argument("--val-ratio", type=float, default=0.2)
    parser.add_argument("--tta", choices=["none", "hflip", "fourcrop"], default="none", help="Test-time augmentation.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    checkpoint = torch.load(args.checkpoint, map_location=device)
    arch = args.arch or checkpoint.get("arch", "resnet18")
    image_size = checkpoint.get("image_size", args.image_size)

    _, eval_tfms = build_transforms(image_size=image_size, augment=False)
    if args.csv:
        dataset = FER2013CsvDataset(args.csv, split=args.split, transform=eval_tfms)
    else:
        dataset = FER2013ImageFolderDataset(
            args.data_dir,
            split=args.split,
            transform=eval_tfms,
            val_ratio=args.val_ratio,
            seed=checkpoint.get("args", {}).get("seed", 42),
        )
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)

    model = build_model(arch, pretrained=False).to(device)
    model.load_state_dict(checkpoint["state_dict"])
    criterion = nn.CrossEntropyLoss()
    if args.tta == "none":
        loss, acc, y_true, y_pred = run_epoch(model, loader, criterion, device)
    else:
        loss, acc, y_true, y_pred = run_eval_epoch(model, loader, criterion, device, tta=args.tta)
    metrics = compute_metrics(y_true, y_pred)
    metrics["loss"] = float(loss)
    metrics["accuracy_direct"] = float(acc)
    metrics["tta"] = args.tta

    suffix = f"eval_{args.split}" if args.tta == "none" else f"eval_{args.split}_{args.tta}"
    out_dir = Path(args.out_dir) if args.out_dir else Path(args.checkpoint).parent / suffix
    out_dir.mkdir(parents=True, exist_ok=True)
    cm = build_confusion_matrix(y_true, y_pred)
    plot_confusion_matrix(cm, out_dir / "confusion_matrix.png", normalize=True)
    save_classification_report(y_true, y_pred, out_dir / "classification_report.txt")
    (out_dir / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Classes: {CLASS_NAMES_ZH}")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(f"Saved evaluation artifacts to: {out_dir}")


if __name__ == "__main__":
    main()
