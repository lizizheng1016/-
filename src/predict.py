from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
import torch.nn.functional as F
from PIL import Image

from .config import CLASS_NAMES_ZH
from .dataset import build_transforms
from .models import SUPPORTED_ARCHES, build_model


SUPPORTED_TTA = ("none", "hflip", "fourcrop")


def load_classifier(checkpoint_path: str | Path, arch: str | None = None, device: torch.device | None = None):
    device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
    checkpoint = torch.load(checkpoint_path, map_location=device)
    arch = arch or checkpoint.get("arch", "resnet18")
    image_size = checkpoint.get("image_size", 224)
    model = build_model(arch, pretrained=False).to(device)
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    _, eval_tfms = build_transforms(image_size=image_size, augment=False)
    return model, eval_tfms, device


@torch.inference_mode()
def predict_image(
    image_path: str | Path,
    checkpoint_path: str | Path,
    arch: str | None = None,
    tta: str = "none",
) -> dict:
    model, eval_tfms, device = load_classifier(checkpoint_path, arch=arch)
    image = Image.open(image_path).convert("RGB")
    tensor = eval_tfms(image).unsqueeze(0).to(device)
    logits = predict_logits(model, tensor, tta=tta)
    probs = F.softmax(logits, dim=1)[0].detach().cpu().numpy()
    pred_idx = int(probs.argmax())
    return {
        "label": CLASS_NAMES_ZH[pred_idx],
        "label_index": pred_idx,
        "confidence": float(probs[pred_idx]),
        "tta": tta,
        "probabilities": {name: float(probs[i]) for i, name in enumerate(CLASS_NAMES_ZH)},
    }


def predict_logits(model: torch.nn.Module, tensor: torch.Tensor, tta: str = "none") -> torch.Tensor:
    if tta == "none":
        return model(tensor)
    if tta == "hflip":
        return (model(tensor) + model(torch.flip(tensor, dims=[3]))) / 2.0
    if tta == "fourcrop":
        resized = F.interpolate(
            tensor,
            scale_factor=1.08,
            mode="bilinear",
            align_corners=False,
            recompute_scale_factor=False,
        )
        top = (resized.size(2) - tensor.size(2)) // 2
        left = (resized.size(3) - tensor.size(3)) // 2
        cropped = resized[:, :, top : top + tensor.size(2), left : left + tensor.size(3)]
        return (
            model(tensor)
            + model(torch.flip(tensor, dims=[3]))
            + model(cropped)
            + model(torch.flip(cropped, dims=[3]))
        ) / 4.0
    raise ValueError(f"tta must be one of: {', '.join(SUPPORTED_TTA)}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Predict one image.")
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--arch", choices=SUPPORTED_ARCHES, default=None)
    parser.add_argument("--tta", choices=SUPPORTED_TTA, default="none")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = predict_image(args.image, args.checkpoint, args.arch, tta=args.tta)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
