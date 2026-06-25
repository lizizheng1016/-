from __future__ import annotations

import argparse
import json
import random
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, WeightedRandomSampler
from tqdm import tqdm

from .config import CLASS_NAMES_ZH, NUM_CLASSES, TrainConfig
from .dataset import FER2013CsvDataset, FER2013ImageFolderDataset, build_transforms, compute_class_weights
from .metrics import build_confusion_matrix, compute_metrics, save_classification_report
from .models import SUPPORTED_ARCHES, build_model
from .predict import SUPPORTED_TTA, predict_logits
from .visualize import plot_confusion_matrix, plot_training_curves


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.benchmark = True


def run_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    optimizer: torch.optim.Optimizer | None = None,
    scaler: torch.amp.GradScaler | None = None,
    mixup_alpha: float = 0.0,
    cutmix_alpha: float = 0.0,
    ema: ModelEma | None = None,
    tta: str = "none",
) -> tuple[float, float, list[int], list[int]]:
    is_train = optimizer is not None
    model.train(is_train)
    total_loss = 0.0
    total_correct = 0
    total_count = 0
    all_true: list[int] = []
    all_pred: list[int] = []

    use_amp = scaler is not None and scaler.is_enabled()

    for images, targets in tqdm(loader, leave=False, desc="train" if is_train else "eval"):
        images = images.to(device)
        targets = targets.to(device)
        with torch.set_grad_enabled(is_train):
            mixed_targets: tuple[torch.Tensor, torch.Tensor, float] | None = None
            if is_train and (mixup_alpha > 0.0 or cutmix_alpha > 0.0):
                images, mixed_targets = apply_mix_augmentation(images, targets, mixup_alpha, cutmix_alpha)
            with torch.amp.autocast(device_type=device.type, enabled=use_amp):
                if not is_train:
                    logits = predict_logits(model, images, tta=tta)
                else:
                    logits = model(images)
                if mixed_targets is None:
                    loss = criterion(logits, targets)
                else:
                    targets_a, targets_b, lam = mixed_targets
                    loss = lam * criterion(logits, targets_a) + (1.0 - lam) * criterion(logits, targets_b)
            if is_train:
                optimizer.zero_grad(set_to_none=True)
                if scaler is not None and scaler.is_enabled():
                    scaler.scale(loss).backward()
                    scaler.step(optimizer)
                    scaler.update()
                else:
                    loss.backward()
                    optimizer.step()
                if ema is not None:
                    ema.update(model)

        preds = logits.argmax(dim=1)
        total_loss += loss.item() * images.size(0)
        total_correct += (preds == targets).sum().item()
        total_count += images.size(0)
        all_true.extend(targets.detach().cpu().tolist())
        all_pred.extend(preds.detach().cpu().tolist())

    return total_loss / total_count, total_correct / total_count, all_true, all_pred


class ModelEma:
    def __init__(self, model: nn.Module, decay: float) -> None:
        if not 0.0 < decay < 1.0:
            raise ValueError("EMA decay must be between 0 and 1.")
        self.decay = decay
        self.shadow = clone_state_dict(model.state_dict())

    @torch.no_grad()
    def update(self, model: nn.Module) -> None:
        current = model.state_dict()
        for name, value in current.items():
            if value.dtype.is_floating_point:
                self.shadow[name].mul_(self.decay).add_(value.detach(), alpha=1.0 - self.decay)
            else:
                self.shadow[name].copy_(value.detach())

    def state_dict(self) -> dict[str, torch.Tensor]:
        return clone_state_dict(self.shadow)

    def copy_to(self, model: nn.Module) -> None:
        model.load_state_dict(self.shadow)


def clone_state_dict(state_dict: dict[str, torch.Tensor]) -> dict[str, torch.Tensor]:
    return {name: tensor.detach().clone() for name, tensor in state_dict.items()}


def apply_mix_augmentation(
    images: torch.Tensor,
    targets: torch.Tensor,
    mixup_alpha: float,
    cutmix_alpha: float,
) -> tuple[torch.Tensor, tuple[torch.Tensor, torch.Tensor, float]]:
    use_cutmix = cutmix_alpha > 0.0 and (mixup_alpha <= 0.0 or random.random() < 0.5)
    alpha = cutmix_alpha if use_cutmix else mixup_alpha
    lam = float(np.random.beta(alpha, alpha))
    index = torch.randperm(images.size(0), device=images.device)
    targets_a = targets
    targets_b = targets[index]

    if use_cutmix:
        bbx1, bby1, bbx2, bby2 = rand_bbox(images.size(), lam)
        mixed_images = images.clone()
        mixed_images[:, :, bby1:bby2, bbx1:bbx2] = images[index, :, bby1:bby2, bbx1:bbx2]
        area = (bbx2 - bbx1) * (bby2 - bby1)
        lam = 1.0 - area / float(images.size(-1) * images.size(-2))
        return mixed_images, (targets_a, targets_b, lam)

    mixed_images = lam * images + (1.0 - lam) * images[index]
    return mixed_images, (targets_a, targets_b, lam)


def rand_bbox(size: torch.Size, lam: float) -> tuple[int, int, int, int]:
    width = int(size[-1])
    height = int(size[-2])
    cut_ratio = np.sqrt(1.0 - lam)
    cut_w = int(width * cut_ratio)
    cut_h = int(height * cut_ratio)
    cx = np.random.randint(width)
    cy = np.random.randint(height)
    bbx1 = int(np.clip(cx - cut_w // 2, 0, width))
    bby1 = int(np.clip(cy - cut_h // 2, 0, height))
    bbx2 = int(np.clip(cx + cut_w // 2, 0, width))
    bby2 = int(np.clip(cy + cut_h // 2, 0, height))
    return bbx1, bby1, bbx2, bby2


def make_train_loader(dataset, batch_size: int, num_workers: int, balanced_sampler: bool) -> DataLoader:
    if not balanced_sampler:
        return DataLoader(dataset, batch_size=batch_size, shuffle=True, num_workers=num_workers, pin_memory=True)
    class_counts = np.bincount(dataset.targets, minlength=NUM_CLASSES).astype(np.float32)
    class_counts = np.maximum(class_counts, 1.0)
    sample_weights = [1.0 / class_counts[target] for target in dataset.targets]
    sampler = WeightedRandomSampler(sample_weights, num_samples=len(sample_weights), replacement=True)
    return DataLoader(dataset, batch_size=batch_size, sampler=sampler, num_workers=num_workers, pin_memory=True)


def build_scheduler(
    optimizer: torch.optim.Optimizer,
    epochs: int,
    warmup_epochs: int,
) -> torch.optim.lr_scheduler.LRScheduler:
    warmup_epochs = max(0, min(warmup_epochs, epochs - 1))
    if warmup_epochs == 0:
        return torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

    def lr_lambda(epoch: int) -> float:
        if epoch < warmup_epochs:
            return float(epoch + 1) / float(warmup_epochs)
        progress = (epoch - warmup_epochs) / float(max(1, epochs - warmup_epochs))
        return 0.5 * (1.0 + np.cos(np.pi * progress))

    return torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda=lr_lambda)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train FER2013 five-class expression classifier.")
    data_group = parser.add_mutually_exclusive_group(required=True)
    data_group.add_argument("--csv", help="Path to fer2013.csv")
    data_group.add_argument("--data-dir", help="Path to FER2013 image folders containing train/ and test/")
    parser.add_argument("--arch", default="resnet18", choices=SUPPORTED_ARCHES)
    parser.add_argument("--epochs", type=int, default=TrainConfig.epochs)
    parser.add_argument("--batch-size", type=int, default=TrainConfig.batch_size)
    parser.add_argument("--lr", type=float, default=TrainConfig.lr)
    parser.add_argument("--weight-decay", type=float, default=TrainConfig.weight_decay)
    parser.add_argument("--image-size", type=int, default=TrainConfig.image_size)
    parser.add_argument("--num-workers", type=int, default=TrainConfig.num_workers)
    parser.add_argument("--seed", type=int, default=TrainConfig.seed)
    parser.add_argument("--output-root", default=str(TrainConfig.output_root))
    parser.add_argument("--no-pretrained", action="store_true", help="Disable ImageNet pretrained weights.")
    parser.add_argument("--resume-checkpoint", default=None, help="Load model weights from an existing checkpoint before training.")
    parser.add_argument("--augment", action="store_true", help="Enable train-time data augmentation.")
    parser.add_argument("--strong-augment", action="store_true", help="Enable stronger train-time augmentation.")
    parser.add_argument("--balanced-loss", action="store_true", help="Use inverse-frequency class weights.")
    parser.add_argument("--balanced-sampler", action="store_true", help="Use WeightedRandomSampler for train split.")
    parser.add_argument("--label-smoothing", type=float, default=0.0, help="Cross-entropy label smoothing, e.g. 0.05.")
    parser.add_argument("--mixup-alpha", type=float, default=0.0, help="MixUp alpha. Set 0 to disable.")
    parser.add_argument("--cutmix-alpha", type=float, default=0.0, help="CutMix alpha. Set 0 to disable.")
    parser.add_argument("--amp", action="store_true", help="Use CUDA automatic mixed precision.")
    parser.add_argument("--ema-decay", type=float, default=0.0, help="EMA model decay, e.g. 0.999. Set 0 to disable.")
    parser.add_argument("--warmup-epochs", type=int, default=0, help="Linear LR warmup epochs before cosine decay.")
    parser.add_argument("--patience", type=int, default=0, help="Early-stop after N epochs without val improvement; 0 disables.")
    parser.add_argument("--test-tta", choices=SUPPORTED_TTA, default="none", help="TTA used for final test evaluation.")
    parser.add_argument("--val-ratio", type=float, default=0.2, help="Validation ratio split from image-folder train set.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    seed_everything(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(args.output_root) / f"{args.arch}_{timestamp}"
    output_dir.mkdir(parents=True, exist_ok=True)

    train_tfms, eval_tfms = build_transforms(
        args.image_size,
        augment=args.augment or args.strong_augment,
        strong_augment=args.strong_augment,
    )
    if args.csv:
        train_set = FER2013CsvDataset(args.csv, split="train", transform=train_tfms)
        val_set = FER2013CsvDataset(args.csv, split="val", transform=eval_tfms)
        test_set = FER2013CsvDataset(args.csv, split="test", transform=eval_tfms)
    else:
        train_set = FER2013ImageFolderDataset(
            args.data_dir,
            split="train",
            transform=train_tfms,
            val_ratio=args.val_ratio,
            seed=args.seed,
        )
        val_set = FER2013ImageFolderDataset(
            args.data_dir,
            split="val",
            transform=eval_tfms,
            val_ratio=args.val_ratio,
            seed=args.seed,
        )
        test_set = FER2013ImageFolderDataset(args.data_dir, split="test", transform=eval_tfms)

    train_loader = make_train_loader(train_set, args.batch_size, args.num_workers, args.balanced_sampler)
    val_loader = DataLoader(val_set, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers, pin_memory=True)
    test_loader = DataLoader(test_set, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers, pin_memory=True)

    resume_checkpoint = torch.load(args.resume_checkpoint, map_location=device) if args.resume_checkpoint else None
    resume_arch = resume_checkpoint.get("arch") if resume_checkpoint else None
    if resume_arch and resume_arch != args.arch:
        raise ValueError(f"resume checkpoint arch is {resume_arch!r}, but --arch is {args.arch!r}")

    model = build_model(args.arch, pretrained=not args.no_pretrained and resume_checkpoint is None).to(device)
    if resume_checkpoint is not None:
        model.load_state_dict(resume_checkpoint["state_dict"])
    class_weights = compute_class_weights(train_set.targets, NUM_CLASSES).to(device) if args.balanced_loss else None
    criterion = nn.CrossEntropyLoss(weight=class_weights, label_smoothing=args.label_smoothing)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    scheduler = build_scheduler(optimizer, args.epochs, args.warmup_epochs)
    scaler = torch.amp.GradScaler(device.type, enabled=args.amp and device.type == "cuda")
    ema = ModelEma(model, args.ema_decay) if args.ema_decay > 0.0 else None

    best_val_acc = -1.0
    epochs_without_improvement = 0
    history: list[dict] = []
    best_path = output_dir / "best_model.pt"

    print(f"Device: {device}")
    print(f"Classes: {CLASS_NAMES_ZH}")
    print(f"Dataset sizes: train={len(train_set)} val={len(val_set)} test={len(test_set)}")
    print(f"Output: {output_dir}")

    for epoch in range(1, args.epochs + 1):
        train_loss, train_acc, _, _ = run_epoch(
            model,
            train_loader,
            criterion,
            device,
            optimizer,
            scaler=scaler,
            mixup_alpha=args.mixup_alpha,
            cutmix_alpha=args.cutmix_alpha,
            ema=ema,
        )
        eval_state = clone_state_dict(model.state_dict()) if ema is not None else None
        if ema is not None:
            ema.copy_to(model)
        val_loss, val_acc, _, _ = run_epoch(model, val_loader, criterion, device)
        if eval_state is not None:
            model.load_state_dict(eval_state)
        scheduler.step()
        history.append(
            {
                "epoch": epoch,
                "train_loss": train_loss,
                "train_acc": train_acc,
                "val_loss": val_loss,
                "val_acc": val_acc,
                "lr": scheduler.get_last_lr()[0],
            }
        )
        print(
            f"Epoch {epoch:03d}/{args.epochs} "
            f"train_loss={train_loss:.4f} train_acc={train_acc:.4f} "
            f"val_loss={val_loss:.4f} val_acc={val_acc:.4f}"
        )
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            epochs_without_improvement = 0
            torch.save(
                {
                    "arch": args.arch,
                    "state_dict": ema.state_dict() if ema is not None else model.state_dict(),
                    "class_names": CLASS_NAMES_ZH,
                    "image_size": args.image_size,
                    "best_val_acc": best_val_acc,
                    "uses_ema": ema is not None,
                    "args": vars(args),
                },
                best_path,
            )
        else:
            epochs_without_improvement += 1
            if args.patience > 0 and epochs_without_improvement >= args.patience:
                print(f"Early stopping after {epoch} epochs without validation improvement.")
                break

    checkpoint = torch.load(best_path, map_location=device)
    model.load_state_dict(checkpoint["state_dict"])
    test_loss, test_acc, y_true, y_pred = run_epoch(model, test_loader, criterion, device, tta=args.test_tta)
    metrics = compute_metrics(y_true, y_pred)
    metrics["test_loss"] = float(test_loss)
    metrics["test_accuracy_direct"] = float(test_acc)
    metrics["best_val_accuracy"] = float(best_val_acc)
    metrics["test_tta"] = args.test_tta
    metrics["uses_ema"] = ema is not None

    cm = build_confusion_matrix(y_true, y_pred)
    plot_confusion_matrix(cm, output_dir / "confusion_matrix.png", normalize=True)
    plot_training_curves(history, output_dir / "training_curves.png")
    save_classification_report(y_true, y_pred, output_dir / "classification_report.txt")

    (output_dir / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    (output_dir / "history.json").write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(f"Saved best model and reports to: {output_dir}")


if __name__ == "__main__":
    main()
