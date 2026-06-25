"""
Grad-CAM Web 可视化界面
支持拖拽上传图片、实时生成热力图、多模型对比
"""
import gradio as gr
import torch
import torch.nn.functional as F
import numpy as np
from PIL import Image
import matplotlib.pyplot as plt
from pathlib import Path
import io

from src.config import CLASS_NAMES_ZH, CLASS_NAMES_EN
from src.dataset import build_transforms
from src.models import build_model, get_gradcam_target_layer
from src.gradcam import GradCAM


# 全局变量
MODEL_CACHE = {}


def load_model(checkpoint_path: str, device):
    """加载模型（带缓存）"""
    if checkpoint_path in MODEL_CACHE:
        return MODEL_CACHE[checkpoint_path]

    checkpoint = torch.load(checkpoint_path, map_location=device)
    arch = checkpoint.get("arch", "resnet18")
    image_size = checkpoint.get("image_size", 224)

    model = build_model(arch, pretrained=False).to(device)
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()

    _, eval_tfms = build_transforms(image_size=image_size, augment=False)

    MODEL_CACHE[checkpoint_path] = {
        'model': model,
        'transforms': eval_tfms,
        'arch': arch
    }

    return MODEL_CACHE[checkpoint_path]


def generate_gradcam(
    image: Image.Image,
    checkpoint_path: str,
    colormap: str = "jet",
    alpha: float = 0.5,
    show_top_n: int = 5
):
    """生成 Grad-CAM 可视化"""

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # 加载模型
    model_info = load_model(checkpoint_path, device)
    model = model_info['model']
    eval_tfms = model_info['transforms']
    arch = model_info['arch']

    # 预处理图像
    x = eval_tfms(image).unsqueeze(0).to(device)

    # 生成 Grad-CAM
    cam_runner = GradCAM(model, get_gradcam_target_layer(model, arch))

    logits = model(x)
    probs = F.softmax(logits, dim=1)
    class_idx = int(probs.argmax(dim=1).item())

    score = logits[:, class_idx].sum()
    model.zero_grad(set_to_none=True)
    score.backward()

    if cam_runner.activations is None or cam_runner.gradients is None:
        raise RuntimeError("Grad-CAM hooks 未捕获激活/梯度")

    weights = cam_runner.gradients.mean(dim=(2, 3), keepdim=True)
    cam = (weights * cam_runner.activations).sum(dim=1, keepdim=True)
    cam = F.relu(cam)
    cam = F.interpolate(cam, size=x.shape[-2:], mode="bilinear", align_corners=False)
    cam = cam[0, 0].detach().cpu().numpy()
    cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)

    all_probs = probs[0].detach().cpu().numpy()
    confidence = float(probs[0, class_idx].item())

    cam_runner.close()

    # 创建可视化
    image_resized = image.resize((cam.shape[1], cam.shape[0]))
    image_arr = np.asarray(image_resized).astype(np.float32) / 255.0

    # 应用热力图
    cam_uint8 = (cam * 255).astype(np.uint8)
    import cv2
    cmap_dict = {
        'jet': cv2.COLORMAP_JET,
        'hot': cv2.COLORMAP_HOT,
        'cool': cv2.COLORMAP_COOL,
        'rainbow': cv2.COLORMAP_RAINBOW,
        'viridis': cv2.COLORMAP_VIRIDIS,
    }
    heatmap = cv2.applyColorMap(cam_uint8, cmap_dict.get(colormap, cv2.COLORMAP_JET))
    heatmap = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0

    # 叠加
    overlay = np.clip(alpha * image_arr + (1 - alpha) * heatmap, 0.0, 1.0)

    # 创建输出图表
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    # 原始图像
    axes[0].imshow(image_arr)
    axes[0].set_title("Original Image", fontsize=14, fontweight='bold', pad=10)
    axes[0].axis('off')

    # Grad-CAM 叠加
    axes[1].imshow(overlay)
    axes[1].set_title(f"Grad-CAM Heatmap\nPrediction: {CLASS_NAMES_EN[class_idx]} ({confidence:.2%})",
                     fontsize=14, fontweight='bold', pad=10)
    axes[1].axis('off')

    # Top N 预测
    sorted_indices = np.argsort(all_probs)[::-1][:show_top_n]
    top_labels = [CLASS_NAMES_EN[i] for i in sorted_indices]
    top_probs = all_probs[sorted_indices]

    colors = ['#10b981' if i == 0 else '#6b7280' for i in range(len(top_probs))]
    bars = axes[2].barh(range(len(top_probs)), top_probs, color=colors, height=0.7)
    axes[2].set_yticks(range(len(top_probs)))
    axes[2].set_yticklabels(top_labels, fontsize=11)
    axes[2].set_xlabel('Confidence', fontsize=12)
    axes[2].set_title(f'Top {show_top_n} Predictions', fontsize=14, fontweight='bold', pad=10)
    axes[2].set_xlim(0, 1)
    axes[2].grid(axis='x', alpha=0.3)

    for i, (bar, prob) in enumerate(zip(bars, top_probs)):
        axes[2].text(prob + 0.02, i, f'{prob:.1%}',
                    va='center', fontsize=10, fontweight='bold')

    plt.tight_layout()

    # 转换为图像
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    buf.seek(0)
    result_image = Image.open(buf)
    plt.close()

    # 生成文本输出
    result_text = f"""
# 🎯 预测结果

**预测类别**: {CLASS_NAMES_ZH[class_idx]} ({CLASS_NAMES_EN[class_idx]})
**置信度**: {confidence:.2%}
**模型架构**: {arch.upper()}

## 📊 Top {show_top_n} 预测

"""
    for i, (idx, prob) in enumerate(zip(sorted_indices, top_probs), 1):
        result_text += f"{i}. **{CLASS_NAMES_ZH[idx]}** - {prob:.2%}\n"

    result_text += f"""

---

💡 **Grad-CAM 解释**:
- 红色/黄色区域表示模型**关注的关键特征**
- 蓝色/绿色区域表示影响较小的区域
- 热力图显示了模型做出预测的**决策依据**
"""

    return result_image, result_text


def create_gradcam_interface(checkpoint_path: str):
    """创建 Gradio 界面"""

    with gr.Blocks(title="Grad-CAM 可视化") as demo:
        gr.Markdown("""
        # Grad-CAM 表情识别可视化

        上传人脸图片，实时查看模型的决策过程和关注区域
        """)

        with gr.Row():
            with gr.Column(scale=1):
                image_input = gr.Image(
                    type="pil",
                    label="上传图片",
                    height=400
                )

                with gr.Accordion("高级设置", open=False):
                    colormap = gr.Dropdown(
                        choices=['jet', 'hot', 'cool', 'rainbow', 'viridis'],
                        value='jet',
                        label="热力图颜色方案"
                    )
                    alpha = gr.Slider(
                        minimum=0,
                        maximum=1,
                        value=0.5,
                        step=0.1,
                        label="叠加透明度"
                    )
                    top_n = gr.Slider(
                        minimum=3,
                        maximum=5,
                        value=5,
                        step=1,
                        label="显示 Top N 预测"
                    )

                generate_btn = gr.Button("🚀 生成 Grad-CAM", variant="primary", size="lg")

            with gr.Column(scale=2):
                output_image = gr.Image(label="Grad-CAM 可视化结果", height=500)
                output_text = gr.Markdown()

        # 示例图片
        gr.Markdown("### 📸 示例图片")
        gr.Examples(
            examples=[
                # 添加你的示例图片路径
            ],
            inputs=image_input,
            label="点击加载示例"
        )

        # 绑定事件
        generate_btn.click(
            fn=lambda img, cm, a, tn: generate_gradcam(
                img, checkpoint_path, cm, a, int(tn)
            ),
            inputs=[image_input, colormap, alpha, top_n],
            outputs=[output_image, output_text]
        )

        gr.Markdown("""
        ---
        ### 💡 使用提示
        - 上传清晰的人脸图片效果最佳
        - 调整**透明度**可以更清楚地看到原图或热力图
        - 不同**颜色方案**适合不同场景：
          - `jet`: 经典彩虹色（推荐）
          - `hot`: 火焰色
          - `viridis`: 科学可视化专用
        """)

    return demo


def main():
    import argparse
    import sys
    import io

    # 设置 UTF-8 输出（Windows 兼容）
    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

    parser = argparse.ArgumentParser(description="启动 Grad-CAM Web 界面")
    parser.add_argument("--checkpoint", required=True, help="模型检查点路径")
    parser.add_argument("--port", type=int, default=7860, help="端口号")
    parser.add_argument("--share", action="store_true", help="生成公开链接")

    args = parser.parse_args()

    # 验证检查点
    if not Path(args.checkpoint).exists():
        print(f"[ERROR] 检查点文件不存在: {args.checkpoint}")
        return

    print(f"[INFO] 正在加载模型: {args.checkpoint}")
    demo = create_gradcam_interface(args.checkpoint)

    print(f"\n{'='*60}")
    print(f"[OK] Grad-CAM Web interface started!")
    print(f"{'='*60}")
    print(f"[LOCAL] http://localhost:{args.port}")
    if args.share:
        print(f"[SHARE] Public link will be displayed after launch")
    print(f"{'='*60}\n")

    demo.launch(
        server_port=args.port,
        share=args.share,
        server_name="0.0.0.0"
    )


if __name__ == "__main__":
    main()
