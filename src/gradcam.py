from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

from .config import CLASS_NAMES_ZH
from .dataset import build_transforms
from .models import SUPPORTED_ARCHES, build_model, get_gradcam_target_layer


class GradCAM:
    def __init__(self, model: torch.nn.Module, target_layer: torch.nn.Module) -> None:
        self.model = model
        self.target_layer = target_layer
        self.activations: torch.Tensor | None = None
        self.gradients: torch.Tensor | None = None
        self.forward_handle = target_layer.register_forward_hook(self._forward_hook)
        self.backward_handle = target_layer.register_full_backward_hook(self._backward_hook)

    def _forward_hook(self, _module, _inputs, output) -> None:
        self.activations = output.detach()

    def _backward_hook(self, _module, _grad_input, grad_output) -> None:
        self.gradients = grad_output[0].detach()

    def close(self) -> None:
        self.forward_handle.remove()
        self.backward_handle.remove()

    def __call__(self, x: torch.Tensor, class_idx: int | None = None) -> tuple[np.ndarray, int, float]:
        logits = self.model(x)
        probs = F.softmax(logits, dim=1)
        if class_idx is None:
            class_idx = int(probs.argmax(dim=1).item())
        score = logits[:, class_idx].sum()
        self.model.zero_grad(set_to_none=True)
        score.backward()
        if self.activations is None or self.gradients is None:
            raise RuntimeError("Grad-CAM hooks did not capture activations/gradients.")
        weights = self.gradients.mean(dim=(2, 3), keepdim=True)
        cam = (weights * self.activations).sum(dim=1, keepdim=True)
        cam = F.relu(cam)
        cam = F.interpolate(cam, size=x.shape[-2:], mode="bilinear", align_corners=False)
        cam = cam[0, 0].detach().cpu().numpy()
        cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
        return cam, class_idx, float(probs[0, class_idx].item())


def overlay_heatmap(image: Image.Image, cam: np.ndarray, out_path: str | Path, label: str, confidence: float) -> None:
    image = image.convert("RGB").resize((cam.shape[1], cam.shape[0]))
    image_arr = np.asarray(image).astype(np.float32) / 255.0
    cmap = plt.get_cmap("jet")(cam)[..., :3]
    overlay = np.clip(0.55 * image_arr + 0.45 * cmap, 0.0, 1.0)

    plt.figure(figsize=(5.2, 5.2))
    plt.imshow(overlay)
    plt.axis("off")
    plt.title(f"Grad-CAM: {label} ({confidence:.2%})")
    plt.tight_layout()
    plt.savefig(out_path, dpi=180, bbox_inches="tight", pad_inches=0.04)
    plt.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Grad-CAM for one image.")
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--arch", choices=SUPPORTED_ARCHES, default=None)
    parser.add_argument("--out", default="outputs/gradcam.png")
    parser.add_argument("--class-idx", type=int, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    checkpoint = torch.load(args.checkpoint, map_location=device)
    arch = args.arch or checkpoint.get("arch", "resnet18")
    image_size = checkpoint.get("image_size", 224)
    model = build_model(arch, pretrained=False).to(device)
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    _, eval_tfms = build_transforms(image_size=image_size, augment=False)

    image = Image.open(args.image).convert("RGB")
    x = eval_tfms(image).unsqueeze(0).to(device)
    cam_runner = GradCAM(model, get_gradcam_target_layer(model, arch))
    cam, class_idx, confidence = cam_runner(x, class_idx=args.class_idx)
    cam_runner.close()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    overlay_heatmap(image, cam, out_path, CLASS_NAMES_ZH[class_idx], confidence)
    print(f"Saved Grad-CAM to {out_path}")


if __name__ == "__main__":
    main()
