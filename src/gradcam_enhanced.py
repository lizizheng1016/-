"""
增强版 Grad-CAM 可视化工具
支持批量处理、多种热力图样式、对比展示
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Tuple

import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
import cv2

from .config import CLASS_NAMES_ZH, CLASS_NAMES_EN
from .dataset import build_transforms
from .models import SUPPORTED_ARCHES, build_model, get_gradcam_target_layer


class GradCAM:
    """改进的 Grad-CAM 实现"""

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

    def __call__(
        self,
        x: torch.Tensor,
        class_idx: int | None = None
    ) -> tuple[np.ndarray, int, float, np.ndarray]:
        """
        返回: (cam, class_idx, confidence, all_probs)
        """
        logits = self.model(x)
        probs = F.softmax(logits, dim=1)

        if class_idx is None:
            class_idx = int(probs.argmax(dim=1).item())

        score = logits[:, class_idx].sum()
        self.model.zero_grad(set_to_none=True)
        score.backward()

        if self.activations is None or self.gradients is None:
            raise RuntimeError("Grad-CAM hooks did not capture activations/gradients.")

        # Grad-CAM 计算
        weights = self.gradients.mean(dim=(2, 3), keepdim=True)
        cam = (weights * self.activations).sum(dim=1, keepdim=True)
        cam = F.relu(cam)
        cam = F.interpolate(cam, size=x.shape[-2:], mode="bilinear", align_corners=False)
        cam = cam[0, 0].detach().cpu().numpy()

        # 归一化
        cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)

        all_probs = probs[0].detach().cpu().numpy()

        return cam, class_idx, float(probs[0, class_idx].item()), all_probs


def apply_colormap(cam: np.ndarray, colormap: str = 'jet') -> np.ndarray:
    """应用热力图颜色映射"""
    # 将 CAM 转换为 0-255
    cam_uint8 = (cam * 255).astype(np.uint8)

    # 使用 OpenCV 的 colormap
    colormap_dict = {
        'jet': cv2.COLORMAP_JET,
        'hot': cv2.COLORMAP_HOT,
        'cool': cv2.COLORMAP_COOL,
        'rainbow': cv2.COLORMAP_RAINBOW,
        'viridis': cv2.COLORMAP_VIRIDIS,
        'plasma': cv2.COLORMAP_PLASMA,
    }

    cmap_id = colormap_dict.get(colormap, cv2.COLORMAP_JET)
    heatmap = cv2.applyColorMap(cam_uint8, cmap_id)
    heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)

    return heatmap.astype(np.float32) / 255.0


def overlay_heatmap_enhanced(
    image: Image.Image,
    cam: np.ndarray,
    out_path: str | Path,
    label: str,
    confidence: float,
    all_probs: np.ndarray,
    colormap: str = 'jet',
    alpha: float = 0.5
) -> None:
    """增强版热力图叠加，包含预测概率分布"""

    # 调整图像大小
    image = image.convert("RGB")
    image_resized = image.resize((cam.shape[1], cam.shape[0]))
    image_arr = np.asarray(image_resized).astype(np.float32) / 255.0

    # 应用热力图
    heatmap = apply_colormap(cam, colormap)

    # 叠加
    overlay = np.clip(alpha * image_arr + (1 - alpha) * heatmap, 0.0, 1.0)

    # 创建图表
    fig = plt.figure(figsize=(14, 5))

    # 原始图像
    ax1 = plt.subplot(1, 3, 1)
    ax1.imshow(image_arr)
    ax1.set_title("原始图像", fontsize=12, fontweight='bold')
    ax1.axis('off')

    # Grad-CAM 叠加
    ax2 = plt.subplot(1, 3, 2)
    ax2.imshow(overlay)
    ax2.set_title(f"Grad-CAM: {label}\n置信度: {confidence:.2%}",
                  fontsize=12, fontweight='bold')
    ax2.axis('off')

    # 预测概率分布
    ax3 = plt.subplot(1, 3, 3)
    sorted_indices = np.argsort(all_probs)[::-1][:5]  # Top 5
    top_labels = [CLASS_NAMES_ZH[i] for i in sorted_indices]
    top_probs = all_probs[sorted_indices]

    colors = ['#10b981' if i == 0 else '#6b7280' for i in range(len(top_probs))]
    bars = ax3.barh(range(len(top_probs)), top_probs, color=colors)
    ax3.set_yticks(range(len(top_probs)))
    ax3.set_yticklabels(top_labels)
    ax3.set_xlabel('置信度', fontsize=10)
    ax3.set_title('Top 5 预测', fontsize=12, fontweight='bold')
    ax3.set_xlim(0, 1)

    # 添加百分比标签
    for i, (bar, prob) in enumerate(zip(bars, top_probs)):
        ax3.text(prob + 0.02, i, f'{prob:.1%}',
                va='center', fontsize=9)

    plt.tight_layout()
    plt.savefig(out_path, dpi=200, bbox_inches='tight')
    plt.close()


def batch_gradcam(
    checkpoint_path: str,
    image_paths: List[str],
    output_dir: str,
    arch: str = None,
    colormap: str = 'jet',
    alpha: float = 0.5
) -> None:
    """批量处理多张图片"""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 加载模型
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    checkpoint = torch.load(checkpoint_path, map_location=device)
    arch = arch or checkpoint.get("arch", "resnet18")
    image_size = checkpoint.get("image_size", 224)

    model = build_model(arch, pretrained=False).to(device)
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()

    _, eval_tfms = build_transforms(image_size=image_size, augment=False)

    # 初始化 Grad-CAM
    cam_runner = GradCAM(model, get_gradcam_target_layer(model, arch))

    print(f"开始处理 {len(image_paths)} 张图片...")

    for i, img_path in enumerate(image_paths, 1):
        try:
            # 加载图像
            image = Image.open(img_path).convert("RGB")
            x = eval_tfms(image).unsqueeze(0).to(device)

            # 生成 Grad-CAM
            cam, class_idx, confidence, all_probs = cam_runner(x)

            # 保存结果
            img_name = Path(img_path).stem
            out_path = output_dir / f"{img_name}_gradcam.png"

            overlay_heatmap_enhanced(
                image, cam, out_path,
                CLASS_NAMES_ZH[class_idx],
                confidence,
                all_probs,
                colormap=colormap,
                alpha=alpha
            )

            print(f"[{i}/{len(image_paths)}] {img_path} -> {CLASS_NAMES_ZH[class_idx]} ({confidence:.2%})")

        except Exception as e:
            print(f"[错误] 处理 {img_path} 失败: {e}")

    cam_runner.close()
    print(f"\n✓ 完成！结果已保存到: {output_dir}")


def compare_models_gradcam(
    checkpoint_paths: List[str],
    model_names: List[str],
    image_path: str,
    output_path: str,
    arch: str = None
) -> None:
    """对比多个模型的 Grad-CAM"""

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # 加载图像
    checkpoint = torch.load(checkpoint_paths[0], map_location=device)
    image_size = checkpoint.get("image_size", 224)
    _, eval_tfms = build_transforms(image_size=image_size, augment=False)

    image = Image.open(image_path).convert("RGB")
    x = eval_tfms(image).unsqueeze(0).to(device)

    # 为每个模型生成 Grad-CAM
    results = []

    for ckpt_path, name in zip(checkpoint_paths, model_names):
        checkpoint = torch.load(ckpt_path, map_location=device)
        arch = arch or checkpoint.get("arch", "resnet18")

        model = build_model(arch, pretrained=False).to(device)
        model.load_state_dict(checkpoint["state_dict"])
        model.eval()

        cam_runner = GradCAM(model, get_gradcam_target_layer(model, arch))
        cam, class_idx, confidence, _ = cam_runner(x)
        cam_runner.close()

        results.append({
            'name': name,
            'cam': cam,
            'label': CLASS_NAMES_ZH[class_idx],
            'confidence': confidence
        })

    # 绘制对比图
    n_models = len(results)
    fig, axes = plt.subplots(1, n_models + 1, figsize=(5 * (n_models + 1), 5))

    # 原始图像
    image_arr = np.asarray(image.resize((results[0]['cam'].shape[1],
                                         results[0]['cam'].shape[0])))
    axes[0].imshow(image_arr)
    axes[0].set_title("原始图像", fontsize=12, fontweight='bold')
    axes[0].axis('off')

    # 每个模型的 Grad-CAM
    for i, result in enumerate(results, 1):
        cam = result['cam']
        heatmap = apply_colormap(cam)
        image_arr_float = image_arr.astype(np.float32) / 255.0
        overlay = np.clip(0.5 * image_arr_float + 0.5 * heatmap, 0.0, 1.0)

        axes[i].imshow(overlay)
        axes[i].set_title(f"{result['name']}\n{result['label']} ({result['confidence']:.2%})",
                         fontsize=12, fontweight='bold')
        axes[i].axis('off')

    plt.tight_layout()
    plt.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close()

    print(f"✓ 模型对比已保存到: {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="增强版 Grad-CAM 可视化")
    parser.add_argument("--checkpoint", required=True, help="模型检查点路径")
    parser.add_argument("--image", help="单张图片路径")
    parser.add_argument("--image-dir", help="图片目录（批量处理）")
    parser.add_argument("--arch", choices=SUPPORTED_ARCHES, default=None)
    parser.add_argument("--out", default="outputs/gradcam", help="输出目录")
    parser.add_argument("--colormap", default="jet",
                       choices=['jet', 'hot', 'cool', 'rainbow', 'viridis', 'plasma'],
                       help="热力图颜色方案")
    parser.add_argument("--alpha", type=float, default=0.5,
                       help="叠加透明度 (0-1)")
    parser.add_argument("--compare", nargs='+',
                       help="对比多个模型（提供多个检查点路径）")
    parser.add_argument("--model-names", nargs='+',
                       help="模型名称（用于对比时的标签）")

    args = parser.parse_args()

    # 模型对比模式
    if args.compare:
        if not args.image:
            raise ValueError("对比模式需要 --image 参数")
        if not args.model_names or len(args.model_names) != len(args.compare):
            raise ValueError("--model-names 数量必须与 --compare 一致")

        compare_models_gradcam(
            args.compare,
            args.model_names,
            args.image,
            args.out,
            args.arch
        )

    # 批量处理模式
    elif args.image_dir:
        image_dir = Path(args.image_dir)
        image_paths = list(image_dir.glob("*.jpg")) + \
                     list(image_dir.glob("*.png")) + \
                     list(image_dir.glob("*.jpeg"))

        if not image_paths:
            print(f"错误: 在 {image_dir} 中未找到图片")
            return

        batch_gradcam(
            args.checkpoint,
            [str(p) for p in image_paths],
            args.out,
            args.arch,
            args.colormap,
            args.alpha
        )

    # 单张图片模式
    elif args.image:
        batch_gradcam(
            args.checkpoint,
            [args.image],
            args.out,
            args.arch,
            args.colormap,
            args.alpha
        )

    else:
        parser.error("必须提供 --image 或 --image-dir 或 --compare")


if __name__ == "__main__":
    main()
