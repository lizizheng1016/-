from __future__ import annotations

import argparse
from pathlib import Path

import gradio as gr
import torch
import torch.nn.functional as F
from PIL import Image

from src.config import CLASS_NAMES_ZH
from src.dataset import build_transforms
from src.ensemble import load_ensemble
from src.models import SUPPORTED_ARCHES
from src.predict import SUPPORTED_TTA, load_classifier, predict_logits


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Launch the FER2013 Gradio GUI.")
    parser.add_argument("--checkpoint", default=None)
    parser.add_argument(
        "--ensemble-checkpoint",
        action="append",
        default=[],
        help="Checkpoint path, optionally suffixed with ::weight. Repeat for ensemble mode.",
    )
    parser.add_argument("--arch", choices=SUPPORTED_ARCHES, default=None)
    parser.add_argument("--tta", choices=SUPPORTED_TTA, default="none")
    parser.add_argument("--server-name", default="127.0.0.1")
    parser.add_argument("--server-port", type=int, default=7860)
    args = parser.parse_args()
    if not args.checkpoint and not args.ensemble_checkpoint:
        parser.error("one of --checkpoint or --ensemble-checkpoint is required")
    return args


def main() -> None:
    args = parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    if args.ensemble_checkpoint:
        models, weights, image_size = load_ensemble(args.ensemble_checkpoint, device)
        _, eval_tfms = build_transforms(image_size=image_size, augment=False)

        @torch.inference_mode()
        def infer(image_path: str) -> tuple[str, dict]:
            image = Image.open(Path(image_path)).convert("RGB")
            tensor = eval_tfms(image).unsqueeze(0).to(device)
            logits = None
            for model, weight in zip(models, weights):
                model_logits = predict_logits(model, tensor, tta=args.tta)
                logits = model_logits * weight if logits is None else logits + model_logits * weight
            probs = F.softmax(logits, dim=1)[0].detach().cpu().numpy()
            pred_idx = int(probs.argmax())
            return (
                f"{CLASS_NAMES_ZH[pred_idx]}  confidence: {probs[pred_idx]:.2%}",
                {name: float(probs[i]) for i, name in enumerate(CLASS_NAMES_ZH)},
            )

        title = "FER2013 Ensemble Expression Classifier"
        description = "ResNet18 + EfficientNet-B0 weighted ensemble."
    else:
        model, eval_tfms, device = load_classifier(args.checkpoint, arch=args.arch, device=device)

        @torch.inference_mode()
        def infer(image_path: str) -> tuple[str, dict]:
            image = Image.open(Path(image_path)).convert("RGB")
            tensor = eval_tfms(image).unsqueeze(0).to(device)
            probs = F.softmax(predict_logits(model, tensor, tta=args.tta), dim=1)[0].detach().cpu().numpy()
            pred_idx = int(probs.argmax())
            return (
                f"{CLASS_NAMES_ZH[pred_idx]}  confidence: {probs[pred_idx]:.2%}",
                {name: float(probs[i]) for i, name in enumerate(CLASS_NAMES_ZH)},
            )

        title = "FER2013 Expression Classifier"
        description = "Single-checkpoint expression classifier."

    demo = gr.Interface(
        fn=infer,
        inputs=gr.Image(type="filepath", label="Upload face image"),
        outputs=[gr.Textbox(label="Prediction"), gr.Label(label="Class probabilities")],
        title=title,
        description=description,
    )
    demo.launch(server_name=args.server_name, server_port=args.server_port)


if __name__ == "__main__":
    main()
