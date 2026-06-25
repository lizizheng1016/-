from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import CLASS_NAMES_EN, FER2013_TO_5CLASS
from src.dataset import build_transforms
from src.models import build_model
from src.predict import predict_logits


class FER2013RowsDataset(Dataset):
    def __init__(self, df: pd.DataFrame, transform) -> None:
        self.df = df.reset_index(drop=False).rename(columns={"index": "original_index"})
        self.transform = transform

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, index: int):
        row = self.df.iloc[index]
        pixels = np.fromstring(row["pixels"], dtype=np.uint8, sep=" ")
        image = Image.fromarray(pixels.reshape(48, 48), mode="L").convert("RGB")
        return self.transform(image), int(row["target"]), int(row["original_index"])


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Find high-confidence noisy FER2013 training labels.")
    parser.add_argument("--csv", default="data/fer2013.csv")
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--arch", default=None)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--confidence", type=float, default=0.88)
    parser.add_argument("--margin", type=float, default=0.25)
    parser.add_argument("--tta", choices=["none", "hflip", "fourcrop"], default="hflip")
    parser.add_argument("--out-report", default="reports/noisy_train_candidates.csv")
    parser.add_argument("--out-clean-csv", default="data/fer2013_cleaned.csv")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    checkpoint = torch.load(args.checkpoint, map_location=device)
    arch = args.arch or checkpoint.get("arch", "resnet18")
    image_size = checkpoint.get("image_size", 224)

    full_df = pd.read_csv(args.csv)
    target_emotions = set(FER2013_TO_5CLASS.keys())
    train_df = full_df[(full_df["Usage"] == "Training") & full_df["emotion"].isin(target_emotions)].copy()
    train_df["target"] = train_df["emotion"].map(FER2013_TO_5CLASS).astype(int)

    _, eval_tfms = build_transforms(image_size=image_size, augment=False)
    dataset = FER2013RowsDataset(train_df, eval_tfms)
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)

    model = build_model(arch, pretrained=False).to(device)
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()

    rows: list[dict] = []
    with torch.inference_mode():
        for images, targets, original_indices in loader:
            images = images.to(device)
            logits = predict_logits(model, images, tta=args.tta)
            probs = torch.softmax(logits, dim=1).detach().cpu()
            top2_probs, top2_classes = probs.topk(2, dim=1)
            for i in range(images.size(0)):
                target = int(targets[i].item())
                pred = int(top2_classes[i, 0].item())
                confidence = float(top2_probs[i, 0].item())
                margin = float((top2_probs[i, 0] - top2_probs[i, 1]).item())
                if pred != target and confidence >= args.confidence and margin >= args.margin:
                    original_index = int(original_indices[i].item())
                    rows.append(
                        {
                            "original_index": original_index,
                            "usage": "Training",
                            "label_index": target,
                            "label_name": CLASS_NAMES_EN[target],
                            "pred_index": pred,
                            "pred_name": CLASS_NAMES_EN[pred],
                            "confidence": confidence,
                            "margin": margin,
                            "emotion": int(full_df.loc[original_index, "emotion"]),
                        }
                    )

    report = pd.DataFrame(rows).sort_values(["confidence", "margin"], ascending=False)
    report_path = Path(args.out_report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report.to_csv(report_path, index=False, encoding="utf-8-sig")

    cleaned_df = full_df.drop(index=report["original_index"].tolist()) if not report.empty else full_df.copy()
    clean_path = Path(args.out_clean_csv)
    clean_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(clean_path, index=False)

    print(f"Device: {device}")
    print(f"Scanned training rows: {len(train_df)}")
    print(f"Flagged noisy candidates: {len(report)}")
    print(f"Report: {report_path}")
    print(f"Clean CSV: {clean_path}")
    if not report.empty:
        print(report.head(20).to_string(index=False))


if __name__ == "__main__":
    main()
