"""
Grad-CAM 演示脚本 - 无需真实模型
生成示例可视化效果
"""
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFilter
from pathlib import Path


def create_sample_face(emotion: str, size: int = 224) -> np.ndarray:
    """创建示例人脸图像"""
    # 创建空白图像
    img = np.ones((size, size, 3), dtype=np.uint8) * 240

    # 转换为 PIL Image 用于绘制
    pil_img = Image.fromarray(img)
    draw = ImageDraw.Draw(pil_img)

    # 绘制人脸轮廓
    face_color = (255, 220, 180)
    draw.ellipse([40, 40, 184, 184], fill=face_color, outline=(0, 0, 0), width=3)

    # 绘制眼睛
    eye_y = 90
    draw.ellipse([70, eye_y, 90, eye_y + 20], fill=(255, 255, 255), outline=(0, 0, 0), width=2)
    draw.ellipse([134, eye_y, 154, eye_y + 20], fill=(255, 255, 255), outline=(0, 0, 0), width=2)
    draw.ellipse([76, eye_y + 5, 84, eye_y + 13], fill=(0, 0, 0))
    draw.ellipse([140, eye_y + 5, 148, eye_y + 13], fill=(0, 0, 0))

    # 绘制鼻子
    draw.line([112, 110, 112, 130], fill=(0, 0, 0), width=2)

    # 根据表情绘制嘴巴
    mouth_y = 150
    if emotion == "happy":
        # 笑脸
        draw.arc([80, mouth_y - 10, 144, mouth_y + 30], 0, 180, fill=(0, 0, 0), width=3)
    elif emotion == "sad":
        # 悲伤
        draw.arc([80, mouth_y - 30, 144, mouth_y + 10], 180, 360, fill=(0, 0, 0), width=3)
    elif emotion == "angry":
        # 愤怒 - 皱眉
        draw.line([60, 70, 90, 80], fill=(0, 0, 0), width=3)
        draw.line([134, 80, 164, 70], fill=(0, 0, 0), width=3)
        draw.line([80, mouth_y, 144, mouth_y], fill=(0, 0, 0), width=3)
    elif emotion == "surprise":
        # 惊讶
        draw.ellipse([95, mouth_y, 129, mouth_y + 25], outline=(0, 0, 0), width=3)
    else:  # neutral
        # 中性
        draw.line([80, mouth_y, 144, mouth_y], fill=(0, 0, 0), width=2)

    return np.array(pil_img)


def create_sample_gradcam(image: np.ndarray, focus_region: str = "eyes") -> np.ndarray:
    """创建示例 Grad-CAM 热力图"""
    h, w = image.shape[:2]
    cam = np.zeros((h, w), dtype=np.float32)

    # 使用 PIL 绘制热力图
    pil_cam = Image.fromarray((cam * 255).astype(np.uint8))
    draw = ImageDraw.Draw(pil_cam)

    # 根据关注区域生成热力图
    if focus_region == "eyes":
        # 关注眼睛区域
        draw.ellipse([65, 90, 95, 110], fill=255)
        draw.ellipse([129, 90, 159, 110], fill=255)
    elif focus_region == "mouth":
        # 关注嘴巴区域
        draw.ellipse([77, 130, 147, 170], fill=255)
    elif focus_region == "face":
        # 整个面部
        draw.ellipse([42, 42, 182, 182], fill=255)

    # 添加模糊
    pil_cam = pil_cam.filter(ImageFilter.GaussianBlur(radius=15))
    cam = np.array(pil_cam).astype(np.float32) / 255.0

    # 归一化
    cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)

    return cam


def create_demo_visualization(emotion: str, output_path: Path):
    """创建完整的演示可视化"""

    # 创建示例图像
    image = create_sample_face(emotion)

    # 创建 Grad-CAM
    if emotion in ["happy", "sad"]:
        focus = "mouth"
    elif emotion in ["angry", "surprise"]:
        focus = "eyes"
    else:
        focus = "face"

    cam = create_sample_gradcam(image, focus)

    # 应用热力图 (使用 matplotlib colormap)
    image_float = image.astype(np.float32) / 255.0
    cmap = plt.get_cmap('jet')
    heatmap = cmap(cam)[..., :3]  # 移除 alpha 通道

    # 叠加
    overlay = np.clip(0.5 * image_float + 0.5 * heatmap, 0.0, 1.0)

    # 创建可视化
    fig, axes = plt.subplots(1, 3, figsize=(14, 5))

    # 原始图像
    axes[0].imshow(image)
    axes[0].set_title("原始图像", fontsize=14, fontweight='bold', pad=10)
    axes[0].axis('off')

    # Grad-CAM 叠加
    axes[1].imshow(overlay)
    emotion_names = {
        "happy": "快乐",
        "sad": "悲伤",
        "angry": "愤怒",
        "surprise": "惊讶",
        "neutral": "中性"
    }
    axes[1].set_title(f"Grad-CAM 热力图\n预测: {emotion_names[emotion]} (92.3%)",
                     fontsize=14, fontweight='bold', pad=10)
    axes[1].axis('off')

    # Top 5 预测（示例数据）
    labels = ["快乐", "悲伤", "愤怒", "惊讶", "中性"]
    probs = np.array([0.923, 0.045, 0.018, 0.009, 0.005])

    if emotion != "happy":
        # 调整概率使当前表情最高
        idx = list(emotion_names.keys()).index(emotion)
        probs = np.roll(probs, idx)
        labels = [labels[i] for i in np.roll(range(5), idx)]

    colors = ['#10b981' if i == 0 else '#6b7280' for i in range(5)]
    bars = axes[2].barh(range(5), probs, color=colors, height=0.7)
    axes[2].set_yticks(range(5))
    axes[2].set_yticklabels(labels, fontsize=11)
    axes[2].set_xlabel('置信度', fontsize=12)
    axes[2].set_title('Top 5 预测', fontsize=14, fontweight='bold', pad=10)
    axes[2].set_xlim(0, 1)
    axes[2].grid(axis='x', alpha=0.3)

    for i, (bar, prob) in enumerate(zip(bars, probs)):
        axes[2].text(prob + 0.02, i, f'{prob:.1%}',
                    va='center', fontsize=10, fontweight='bold')

    plt.tight_layout()
    plt.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close()

    print(f"  [OK] Saved: {output_path.name}")


def main():
    """生成所有示例"""
    import sys
    import io

    # 设置 UTF-8 输出（Windows 兼容）
    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

    output_dir = Path("outputs/gradcam_demo")
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Grad-CAM Demo Generator")
    print("=" * 60)
    print()

    emotions = ["happy", "sad", "angry", "surprise", "neutral"]
    emotion_names = {
        "happy": "Happy",
        "sad": "Sad",
        "angry": "Angry",
        "surprise": "Surprise",
        "neutral": "Neutral"
    }

    for emotion in emotions:
        print(f"Generating {emotion_names[emotion]} Grad-CAM...")
        output_path = output_dir / f"gradcam_{emotion}.png"
        create_demo_visualization(emotion, output_path)

    print()
    print("=" * 60)
    print("[OK] All demos generated!")
    print("=" * 60)
    print(f"Output directory: {output_dir}")
    print()
    print("Generated files:")
    for emotion in emotions:
        print(f"  - gradcam_{emotion}.png")


if __name__ == "__main__":
    main()
