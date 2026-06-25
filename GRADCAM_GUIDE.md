# 🔥 Grad-CAM 可视化工具使用指南

## 📖 简介

Grad-CAM (Gradient-weighted Class Activation Mapping) 是一种可视化深度学习模型决策过程的技术。通过显示模型关注的图像区域，我们可以：

- ✅ **理解模型的决策依据**
- ✅ **发现模型的偏见和错误**
- ✅ **提升模型的可信度**
- ✅ **调试和改进模型**

---

## 🚀 快速开始

### 方式 1: 一键启动（推荐）

```powershell
# Windows PowerShell
.\scripts\run_gradcam.ps1
```

会出现交互式菜单，选择你想要的模式。

---

### 方式 2: 命令行使用

#### 单张图片可视化

```bash
# 基础用法
python -m src.gradcam_enhanced \
    --checkpoint outputs/resnet18_xxx/best_model.pt \
    --image examples/happy_face.jpg \
    --out outputs/gradcam

# 自定义热力图颜色
python -m src.gradcam_enhanced \
    --checkpoint outputs/resnet18_xxx/best_model.pt \
    --image examples/happy_face.jpg \
    --out outputs/gradcam \
    --colormap viridis \
    --alpha 0.6
```

**输出**: 
- `outputs/gradcam/happy_face_gradcam.png` - 三栏对比图（原图 + Grad-CAM + Top 5 预测）

---

#### 批量处理多张图片

```bash
python -m src.gradcam_enhanced \
    --checkpoint outputs/resnet18_xxx/best_model.pt \
    --image-dir data/test_images \
    --out outputs/gradcam_batch \
    --colormap jet
```

**输出**:
- 为目录中的每张图片生成 Grad-CAM 可视化

---

#### 多模型对比

```bash
python -m src.gradcam_enhanced \
    --compare outputs/resnet18_xxx/best_model.pt outputs/mobilenet_xxx/best_model.pt \
    --model-names ResNet18 MobileNetV2 \
    --image examples/happy_face.jpg \
    --out outputs/model_comparison.png
```

**输出**:
- 一张图展示不同模型关注的区域差异

---

### 方式 3: Web 交互界面（最推荐！）

```bash
# 启动 Web 界面
python -m app.gradcam_web --checkpoint outputs/resnet18_xxx/best_model.pt --port 7860

# 生成公开分享链接
python -m app.gradcam_web --checkpoint outputs/resnet18_xxx/best_model.pt --share
```

访问 **http://localhost:7860**，你会看到：

- 🎨 **拖拽上传图片**
- ⚡ **实时生成 Grad-CAM**
- 🎛️ **调整热力图样式**（颜色、透明度）
- 📊 **查看 Top N 预测**

---

## 🎨 参数说明

### 热力图颜色方案 (`--colormap`)

| 颜色方案 | 适用场景 | 效果 |
|---------|---------|------|
| `jet` | 通用（默认） | 🌈 经典彩虹色，对比明显 |
| `hot` | 突出高激活区域 | 🔥 火焰色，从黑到红到黄 |
| `cool` | 冷色调 | 🧊 蓝绿色系 |
| `viridis` | 科学可视化 | 🌌 色盲友好，从紫到黄 |
| `plasma` | 高对比度 | 💜 紫红色系 |
| `rainbow` | 彩虹效果 | 🌈 全光谱色彩 |

### 叠加透明度 (`--alpha`)

- **0.3** - 突出原图细节
- **0.5** - 平衡（默认）
- **0.7** - 突出热力图

### Top N 预测 (`--top-n`)

- 显示模型预测的前 N 个类别及其置信度
- 默认显示 Top 5

---

## 📊 输出示例

### 增强版 Grad-CAM 输出

```
┌────────────────┬────────────────┬────────────────┐
│   原始图像      │  Grad-CAM 叠加  │  Top 5 预测    │
│                │                │                │
│   [人脸图片]    │  [热力图叠加]   │  快乐  87.6%   │
│                │                │  惊讶  8.2%    │
│                │  预测: 快乐     │  中性  3.1%    │
│                │  置信度: 87.6%  │  悲伤  0.8%    │
│                │                │  愤怒  0.3%    │
└────────────────┴────────────────┴────────────────┘
```

---

## 💡 使用技巧

### 1. 理解热力图

**热色区域（红色/黄色）**:
- 模型**强烈关注**的区域
- 对分类决策**贡献最大**
- 通常是表情的关键特征（眼睛、嘴巴）

**冷色区域（蓝色/绿色）**:
- 模型关注较少的区域
- 对决策影响较小
- 可能是背景或不重要的特征

### 2. 发现模型问题

**正常情况**:
- 热力图集中在**面部特征**（眼睛、嘴巴、眉毛）
- 不同表情关注的区域有明显差异

**异常情况**（需要注意）:
- 热力图集中在**背景**上
- 关注的区域与表情无关
- 预测错误时的热力图不合理

### 3. 对比不同模型

使用 `--compare` 模式查看：
- 不同架构关注的区域差异
- 哪个模型更关注正确的特征
- 模型的泛化能力差异

### 4. 批量分析

```bash
# 批量处理测试集
python -m src.gradcam_enhanced \
    --checkpoint outputs/resnet18_xxx/best_model.pt \
    --image-dir data/fer2013_test \
    --out outputs/test_gradcam

# 然后手动查看哪些预测错误的案例
```

---

## 🎯 实际应用场景

### 场景 1: 模型调试

**问题**: 模型在某些图片上预测错误

**解决**:
1. 生成错误预测的 Grad-CAM
2. 查看模型关注的区域是否合理
3. 如果关注背景 → 需要更好的数据增强
4. 如果关注错误特征 → 可能需要更多训练数据

### 场景 2: 模型选择

**问题**: 多个模型准确率相近，如何选择？

**解决**:
```bash
python -m src.gradcam_enhanced \
    --compare model1.pt model2.pt model3.pt \
    --model-names ResNet18 MobileNet EfficientNet \
    --image test.jpg
```

选择**关注更合理区域**的模型。

### 场景 3: 向用户解释

**问题**: 用户不信任模型预测

**解决**:
- 使用 Web 界面展示 Grad-CAM
- 用红色高亮显示模型的关注区域
- 配合 Top N 预测增强可信度

### 场景 4: 研究论文/报告

**需求**: 需要可视化模型的决策过程

**解决**:
```bash
# 生成高质量图片（DPI 200）
python -m src.gradcam_enhanced \
    --checkpoint best_model.pt \
    --image-dir paper_examples \
    --out figures/gradcam \
    --colormap viridis  # 科学可视化推荐
```

---

## 🔧 高级用法

### 自定义模型层

默认情况下，Grad-CAM 自动选择最后一个卷积层。如果需要自定义：

1. 编辑 `src/models.py` 中的 `get_gradcam_target_layer()` 函数
2. 指定你想要可视化的层

### 保存中间结果

```python
from src.gradcam_enhanced import batch_gradcam

# 在 Python 脚本中调用
batch_gradcam(
    checkpoint_path="outputs/resnet18_xxx/best_model.pt",
    image_paths=["img1.jpg", "img2.jpg"],
    output_dir="results",
    colormap="viridis",
    alpha=0.6
)
```

### 集成到推理流程

```python
from src.gradcam import GradCAM
from src.models import build_model, get_gradcam_target_layer

# 加载模型
model = build_model("resnet18")
model.load_state_dict(checkpoint["state_dict"])

# 初始化 Grad-CAM
cam_runner = GradCAM(model, get_gradcam_target_layer(model, "resnet18"))

# 对每张图片生成 Grad-CAM
for image in images:
    cam, class_idx, confidence, probs = cam_runner(image)
    # 处理结果...

cam_runner.close()
```

---

## 📚 相关资源

### 论文
- [Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization](https://arxiv.org/abs/1610.02391)

### 相关工具
- **原版 Grad-CAM**: 基础版本（`src/gradcam.py`）
- **增强版**: 本文档介绍的版本（`src/gradcam_enhanced.py`）
- **Web 界面**: 交互式可视化（`app/gradcam_web.py`）

---

## 🐛 常见问题

### Q1: 热力图全部是蓝色

**原因**: 模型对该图片的预测置信度很低

**解决**: 
- 检查图片是否符合训练数据分布
- 尝试预处理（裁剪、对齐、调整亮度）

### Q2: 热力图集中在背景

**原因**: 模型学习到了错误的特征

**解决**:
- 增加数据增强
- 使用更多训练数据
- 检查数据集是否有偏见

### Q3: Web 界面启动失败

**原因**: Gradio 未安装或端口被占用

**解决**:
```bash
pip install gradio
# 或使用不同端口
python -m app.gradcam_web --checkpoint model.pt --port 7861
```

### Q4: 批量处理速度慢

**解决**:
- 使用 GPU: 确保 PyTorch 安装了 CUDA 版本
- 减小图片分辨率
- 使用更轻量的模型（MobileNet）

---

## 🎉 总结

Grad-CAM 是理解和调试深度学习模型的强大工具。通过可视化模型的关注区域，我们可以：

✅ **提升模型可解释性**  
✅ **发现并修复模型问题**  
✅ **增强用户信任**  
✅ **加速研究和开发**

**立即尝试**:
```powershell
.\scripts\run_gradcam.ps1
```

祝可视化愉快！🚀
