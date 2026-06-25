# FER2013 五类人脸表情识别 —— 项目技术分析文档

> 文档版本：2026-06-18  
> 项目路径：`D:\face`  
> 框架：PyTorch · torchvision · FastAPI · Gradio

---

## 目录

1. [项目全景](#1-项目全景)
2. [目录结构与模块职责](#2-目录结构与模块职责)
3. [数据流水线](#3-数据流水线)
4. [模型设计](#4-模型设计)
5. [训练算法详解](#5-训练算法详解)
   - 5.1 MixUp 数据增强
   - 5.2 CutMix 数据增强
   - 5.3 指数移动平均（EMA）
   - 5.4 余弦退火 + Warmup 学习率
   - 5.5 类别平衡策略
6. [推理与测试时增强（TTA）](#6-推理与测试时增强tta)
7. [模型集成（Ensemble）](#7-模型集成ensemble)
8. [Grad-CAM 可解释性](#8-grad-cam-可解释性)
9. [评估指标体系](#9-评估指标体系)
10. [部署层：API 与 GUI](#10-部署层api-与-gui)
11. [完整数据流图](#11-完整数据流图)
12. [关键超参数速查](#12-关键超参数速查)

---

## 1. 项目全景

本项目是一个**端到端的人脸表情识别系统**，在 FER2013 公开数据集上完成五类表情分类任务。

| 维度 | 内容 |
|------|------|
| 任务 | 5 分类（快乐 / 悲伤 / 愤怒 / 惊讶 / 中性） |
| 数据集 | FER2013（48×48 灰度图，CSV 格式） |
| 骨干网络 | ResNet18 / ResNet50 / MobileNetV2 / EfficientNet-B0 |
| 最佳准确率 | **81.10%**（集成模型，测试集） |
| 部署方式 | FastAPI REST API + Gradio Web GUI |

### 标签映射

FER2013 原始有 7 类，本项目剔除 **Disgust（1）** 和 **Fear（2）**，保留五类并重新编号：

```
FER2013 原始标签          本项目标签
───────────────────────────────────
3 (Happy)    ───►  0 (快乐)
4 (Sad)      ───►  1 (悲伤)
0 (Angry)    ───►  2 (愤怒)
5 (Surprise) ───►  3 (惊讶)
6 (Neutral)  ───►  4 (中性)
1 (Disgust)  ───►  × 丢弃
2 (Fear)     ───►  × 丢弃
```

---

## 2. 目录结构与模块职责

```
D:\face/
│
├── src/                        # 核心算法库
│   ├── config.py               # 全局常量与默认超参
│   ├── dataset.py              # 数据集 & 数据增强流水线
│   ├── models.py               # 骨干网络工厂 & Grad-CAM 层注册
│   ├── train.py                # 训练主循环（含 MixUp/CutMix/EMA/AMP）
│   ├── evaluate.py             # 单模型评估脚本
│   ├── ensemble.py             # 多模型加权集成评估
│   ├── predict.py              # 单图推理 & TTA
│   ├── gradcam.py              # Grad-CAM 热力图生成
│   ├── metrics.py              # 准确率/精确率/召回率/F1 计算
│   └── visualize.py            # 混淆矩阵 & 训练曲线绘制
│
├── app/
│   ├── api.py                  # FastAPI REST 接口
│   └── gui.py                  # Gradio Web GUI（支持单模型 & 集成）
│
├── scripts/                    # PowerShell 一键脚本
│   ├── run_resnet18.ps1
│   ├── run_mobilenetv2.ps1
│   ├── run_high_accuracy.ps1   # EfficientNet-B0 高精度配置
│   ├── eval_best_tta.ps1
│   └── eval_ensemble_hflip.ps1
│
├── data/
│   ├── fer2013.csv             # 主数据集
│   └── fer2013_cleaned.csv     # 去噪版本
│
├── reports/
│   └── 实验报告.md
│
├── download_dataset.py         # 从 Kaggle 自动下载数据集
└── requirements.txt
```

---

## 3. 数据流水线

### 3.1 两种数据源

`src/dataset.py` 实现了两种 `Dataset` 子类，对外接口完全一致：

```
┌─────────────────────────────────┐
│  FER2013CsvDataset              │  ◄── data/fer2013.csv
│  (标准 Kaggle CSV 格式)          │      emotion | pixels | Usage
└────────────┬────────────────────┘
             │  __getitem__
             ▼
         像素字符串 ──► np.uint8[2304] ──► 48×48 灰度图 ──► PIL RGB

┌─────────────────────────────────┐
│  FER2013ImageFolderDataset      │  ◄── data/train/happy/*.jpg
│  (图像文件夹格式)                │      data/test/sad/*.png  ...
└────────────┬────────────────────┘
             │  __getitem__
             ▼
         Image.open ──► PIL RGB
```

**数据集划分**（CSV 模式直接使用 `Usage` 字段）：

| Usage 字段 | 对应 split |
|-----------|-----------|
| `Training` | `train` |
| `PublicTest` | `val` |
| `PrivateTest` | `test` |

### 3.2 图像变换流水线

```
训练集（--augment）
─────────────────────────────────────────────────────────
Resize(224×224)
  │
  ├─► [普通增强]  RandomHorizontalFlip(p=0.5)
  │               RandomRotation(±12°)
  │               RandomAffine(translate=0.08, scale=0.92~1.08)
  │               ColorJitter(brightness/contrast=0.15)
  │
  └─► [强增强额外加] RandomPerspective(distortion=0.12, p=0.2)
                    RandomGrayscale(p=0.08)
                    更大幅度的旋转、平移、缩放
  │
ToTensor()
Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])

验证/测试集（无随机性，保证可复现）
─────────────────────────────────────────────────────────
Resize(224×224) → ToTensor() → Normalize(ImageNet)
```

> **为何用 ImageNet 均值归一化？**  
> 骨干网络的预训练权重是在 ImageNet（RGB 彩色图）上训练的。灰度图先复制为三通道 RGB 后，按相同统计量归一化，使输入分布尽量接近预训练时的分布，有助于加速收敛并保留预训练特征。

### 3.3 类别平衡采样

当使用 `--balanced-sampler` 时，通过 `WeightedRandomSampler` 让每个 mini-batch 中各类别出现概率接近均匀：

```python
class_counts = np.bincount(dataset.targets)          # 统计每类样本数
sample_weights = [1.0 / class_counts[t] for t in targets]  # 稀有类权重高
sampler = WeightedRandomSampler(sample_weights, replacement=True)
```

---

## 4. 模型设计

### 4.1 迁移学习策略

所有骨干网络均采用相同策略：

```
ImageNet 预训练权重（冻结卷积特征提取部分）
          ↓
    特征提取骨干（保留）
          ↓
    原始分类头（丢弃）
          ↓
  Linear(in_features, 5)   ← 新增，随机初始化
```

四种网络的分类头替换位置：

| 骨干网络 | 替换目标 | 输入特征维度 |
|---------|---------|------------|
| ResNet18 | `model.fc` | 512 |
| ResNet50 | `model.fc` | 2048 |
| MobileNetV2 | `model.classifier[1]` | 1280 |
| EfficientNet-B0 | `model.classifier[1]` | 1280 |

### 4.2 ResNet18 残差块结构

ResNet 的核心思想是**残差学习（Residual Learning）**，通过恒等映射绕过非线性层，解决深层网络的梯度消失问题：

```
输入 x
  │
  ├──────────────────── 捷径（shortcut） ─────────────────────┐
  │                                                           │
  ▼                                                           │
Conv2d(3×3) → BN → ReLU                                      │
  ▼                                                           │
Conv2d(3×3) → BN                                             │
  ▼                                                           │
       +  ◄──────────────────────────────────────────────────┘
  ▼
ReLU
  ▼
输出 F(x) + x
```

**数学表达**：`output = F(x, {Wᵢ}) + x`

- 当网络退化为恒等映射时，只需令 `F(x)→0`，比直接学习恒等映射更容易
- 捷径连接不引入额外参数（维度不变时）

### 4.3 MobileNetV2 倒残差结构

与 ResNet 的"宽→窄→宽"不同，MobileNetV2 采用**倒残差（Inverted Residual）**：先升维再降维，利用深度可分离卷积减少计算量：

```
输入（低维，如 16 通道）
  │
  ▼
1×1 Conv（升维 ×6，如 96 通道）→ BN → ReLU6   ← 展开层
  ▼
3×3 DepthwiseConv（96 通道）→ BN → ReLU6      ← 深度卷积
  ▼
1×1 Conv（降维回 16 通道）→ BN                ← 投影层（无激活）
  ▼
  +  ◄── 捷径（仅当 stride=1 且输入输出维度相同时）
  ▼
输出
```

**深度可分离卷积的计算量对比**（与普通卷积）：

```
普通卷积计算量：  K × K × Cᵢₙ × Cₒᵤₜ × H × W
深度可分离计算量：K × K × Cᵢₙ × H × W  +  Cᵢₙ × Cₒᵤₜ × H × W
节省比例：约 1/Cₒᵤₜ + 1/K²   （K=3时约节省 8~9倍计算量）
```

---

## 5. 训练算法详解

### 5.1 MixUp 数据增强

**原理**：对两个样本做线性插值，生成虚拟训练样本，迫使模型学习更平滑的决策边界。

```
λ ~ Beta(α, α)      α 由 --mixup-alpha 控制

混合图像：x̃ = λ·xᵢ + (1-λ)·xⱼ
混合损失：L = λ·L(ŷ, yᵢ) + (1-λ)·L(ŷ, yⱼ)
```

**示意**（α=0.2 时 λ 的分布呈 U 形，大多数情况接近 0 或 1）：

```
λ=1.0  ─── 完全使用样本 i（无混合）
λ=0.5  ─── 两个样本各占一半
λ=0.0  ─── 完全使用样本 j（无混合）
```

**代码位置**：`src/train.py → apply_mix_augmentation()`

```python
lam = float(np.random.beta(alpha, alpha))
index = torch.randperm(images.size(0))           # 随机配对
mixed_images = lam * images + (1.0 - lam) * images[index]
loss = lam * criterion(logits, targets_a) + (1.0 - lam) * criterion(logits, targets_b)
```

---

### 5.2 CutMix 数据增强

**原理**：从图像 B 中随机裁取一个矩形区域，粘贴到图像 A 上，标签按面积比例混合。比 MixUp 保留更真实的局部纹理。

```
原始图像 A          图像 B 的裁块         混合结果
┌──────────┐      ┌──────────┐       ┌──────────┐
│          │      │  ┌────┐  │       │  ┌────┐  │
│    A     │  +   │  │ B  │  │  ──►  │  │ B  │  │
│          │      │  └────┘  │       │  └────┘  │
└──────────┘      └──────────┘       └──────────┘

λ_actual = 1 - (裁块面积 / 总面积)
损失 = λ_actual·L(ŷ, yA) + (1-λ_actual)·L(ŷ, yB)
```

**裁块坐标生成**（`src/train.py → rand_bbox()`）：

```python
cut_ratio = sqrt(1 - λ)            # 裁块边长比例
cut_w = int(width * cut_ratio)
cut_h = int(height * cut_ratio)
cx, cy = random center             # 随机中心点
bbx1 = clip(cx - cut_w//2, 0, width)
bby1 = clip(cy - cut_h//2, 0, height)
```

**MixUp vs CutMix 的选择策略**（本项目代码）：

```python
use_cutmix = cutmix_alpha > 0 and (mixup_alpha <= 0 or random() < 0.5)
# 两者都开启时，50% 概率随机选一种
```

---

### 5.3 指数移动平均（EMA）

**问题**：训练末期模型参数在最优值附近震荡，单点快照可能恰好处于谷底之外。

**解决**：维护一个"影子模型"，其参数是历史参数的指数加权平均，平滑掉噪声。

```
shadow_t = decay × shadow_{t-1} + (1 - decay) × θ_t

decay = 0.999（--ema-decay 参数）意味着：
  当前步参数权重：1 - 0.999 = 0.001（0.1%）
  历史参数权重：  0.999（99.9%）
  有效平均窗口：  约 1/(1-0.999) = 1000 步
```

**训练 vs 评估切换**（`src/train.py`）：

```python
# 评估时临时切换到 EMA 权重
eval_state = clone_state_dict(model.state_dict())   # 保存当前权重
ema.copy_to(model)                                  # 加载 EMA 权重
val_loss, val_acc = run_epoch(model, val_loader)    # 用 EMA 评估
model.load_state_dict(eval_state)                   # 还原训练权重
```

**效果**：EMA 模型通常比单个 checkpoint 提升 0.3%~1.0% 准确率。

---

### 5.4 余弦退火 + Warmup 学习率

**整体形状**：

```
学习率
 │
 │   ╱ Warmup（线性上升）╲                                  ╲
 │  ╱                    ╲                                    ╲
 │ ╱                      ╲______________________________ 余弦退火
 └─────────────────────────────────────────────────────► Epoch
   0    warmup_epochs               epochs
```

**数学公式**：

```
Warmup 阶段（epoch < warmup_epochs）：
  lr(e) = lr_base × (e + 1) / warmup_epochs

余弦退火阶段（epoch ≥ warmup_epochs）：
  progress = (e - warmup_epochs) / (epochs - warmup_epochs)
  lr(e) = lr_base × 0.5 × (1 + cos(π × progress))
```

**为何需要 Warmup？**  
预训练模型的特征层权重已经收敛，训练初期用大学习率更新会破坏预训练特征。Warmup 让学习率从小值线性增长，使新加入的分类头先稳定，再联合更新整个网络。

---

### 5.5 类别平衡策略

FER2013 各类别样本数不均衡（Happy 和 Neutral 样本较多，Surprise 较少）。

**方式一：加权损失（--balanced-loss）**

```python
weights = total_samples / (num_classes × per_class_count)
# Surprise 样本少 → 权重高 → 分类错 Surprise 时 loss 更大
criterion = CrossEntropyLoss(weight=weights)
```

**方式二：加权采样（--balanced-sampler）**

```python
# 少数类样本被重复抽样，多数类样本被欠采样
sample_weights = [1.0 / class_count[label] for label in all_labels]
sampler = WeightedRandomSampler(sample_weights, replacement=True)
```

两种方式的区别：

| | 加权损失 | 加权采样 |
|--|---------|---------|
| 原理 | 少数类 loss 放大 | 少数类被多次看到 |
| 训练数据量 | 完整数据 | 有效数据量缩小（多数类欠采） |
| 适用场景 | 不均衡程度中等 | 严重不均衡 |
| 本项目推荐 | ✅ 默认优先 | 可叠加使用 |

---

## 6. 推理与测试时增强（TTA）

TTA（Test-Time Augmentation）在推理时对同一张图做多次变换，平均各次预测的 logits，降低预测方差。

### 三种 TTA 模式（`src/predict.py`）

**1. `none`（无 TTA）**
```
原图 → 模型 → logits
```

**2. `hflip`（水平翻转平均）**
```
原图     → 模型 → logits₁
水平翻转  → 模型 → logits₂

最终 logits = (logits₁ + logits₂) / 2
```
> 人脸表情左右对称，水平翻转不改变情绪含义，这是最稳定的 TTA 策略。

**3. `fourcrop`（四次变换平均）**
```
原图         → logits₁
原图翻转      → logits₂
中心放大裁剪  → logits₃
裁剪翻转      → logits₄

最终 logits = (logits₁ + logits₂ + logits₃ + logits₄) / 4
```

| 模式 | 推理次数 | 准确率提升 | 速度 |
|------|---------|-----------|------|
| none | 1× | baseline | 最快 |
| hflip | 2× | +0.3~0.6% | 中等 |
| fourcrop | 4× | +0.5~1.0% | 较慢 |

---

## 7. 模型集成（Ensemble）

`src/ensemble.py` 实现了多模型**加权 logits 平均集成**：

```
图像输入
   │
   ├── ResNet18     → logits_r × w₁ ─┐
   │                                  │
   ├── EfficientNet-B0 → logits_e × w₂ ─┤ → 加权求和 → argmax → 预测类别
   │                                  │
   └── [更多模型 ...]  → logits_x × wₙ ─┘
```

**权重归一化**：
```python
weights = [w / sum(weights) for w in weights]
```

**调用示例**：
```powershell
python -m src.ensemble \
  --csv data/fer2013.csv \
  --checkpoint outputs/resnet18_xxx/best_model.pt::1.0 \
  --checkpoint outputs/efficientnet_b0_yyy/best_model.pt::1.2 \
  --tta hflip
```

**为何集成有效？**  
不同架构的模型在不同类型的样本上各有优劣，错误分布不完全重合，平均后可以互补，从而提升整体准确率（本项目集成达到 **81.10%** vs 单模型约 78~79%）。

---

## 8. Grad-CAM 可解释性

Grad-CAM（Gradient-weighted Class Activation Mapping）可视化模型"看了哪里"做出预测。

### 8.1 算法原理

```
步骤①：前向传播，得到最后卷积层的特征图 A^k（形状 H×W，共 K 个通道）

步骤②：对目标类别 c 的 logit 求梯度，反向传播到特征图：
        α^k_c = (1/Z) Σᵢ Σⱼ (∂y^c / ∂A^k_ij)    ← 全局平均池化梯度

步骤③：用梯度权重对特征图加权求和，并经 ReLU 过滤负值：
        L^c_GradCAM = ReLU(Σₖ α^k_c · A^k)

步骤④：双线性插值上采样到原图尺寸，归一化到 [0, 1]

步骤⑤：叠加到原图上（热力图）
```

**直觉理解**：

- `α^k_c` 表示"第 k 个特征通道对预测类别 c 有多重要"
- 重要通道的激活值大的空间位置 → 热力图亮点
- **ReLU** 过滤掉负贡献（那些会抑制当前预测类别的区域）

### 8.2 各骨干网络的目标层

| 骨干网络 | Grad-CAM 目标层 | 说明 |
|---------|----------------|------|
| ResNet18/50 | `model.layer4[-1]` | 最后一个残差块 |
| MobileNetV2 | `model.features[-1]` | 最后一个倒残差块 |
| EfficientNet-B0 | `model.features[-1]` | 最后一个 MBConv 块 |

### 8.3 代码实现（`src/gradcam.py`）

```python
class GradCAM:
    def __init__(self, model, target_layer):
        # 注册钩子：捕获前向激活和反向梯度
        self.forward_handle  = target_layer.register_forward_hook(self._forward_hook)
        self.backward_handle = target_layer.register_full_backward_hook(self._backward_hook)

    def __call__(self, x, class_idx=None):
        logits = self.model(x)                          # 前向传播
        logits[:, class_idx].sum().backward()           # 对目标类别求梯度
        
        weights = self.gradients.mean(dim=(2, 3))       # 全局平均池化
        cam = (weights * self.activations).sum(dim=1)   # 加权求和
        cam = F.relu(cam)                               # 去除负值
        cam = F.interpolate(cam, size=x.shape[-2:])     # 上采样
        return normalize(cam)                           # [0, 1] 归一化
```

**热力图叠加（55% 原图 + 45% jet 色图）**：

```python
overlay = 0.55 * image_arr + 0.45 * jet_colormap(cam)
```

---

## 9. 评估指标体系

`src/metrics.py` 计算以下指标：

### 9.1 基本指标

| 指标 | 公式 | 含义 |
|------|------|------|
| 准确率（Accuracy） | TP_all / N | 整体预测正确率 |
| 精确率（Precision） | TP / (TP + FP) | 预测为某类中真正属于该类的比例 |
| 召回率（Recall） | TP / (TP + FN) | 某类真实样本被正确找回的比例 |
| F1 | 2×P×R / (P+R) | 精确率与召回率的调和平均 |

### 9.2 两种平均方式

**Macro 平均**：各类别等权，反映少数类别性能
```
Macro-F1 = (F1_快乐 + F1_悲伤 + F1_愤怒 + F1_惊讶 + F1_中性) / 5
```

**Weighted 平均**：按样本数加权，反映整体数据分布
```
Weighted-F1 = Σᵢ (样本数ᵢ / 总样本数) × F1ᵢ
```

### 9.3 混淆矩阵

行=真实类别，列=预测类别，对角线为正确预测：

```
          预测→  快乐  悲伤  愤怒  惊讶  中性
真实↓
快乐           [0.90  0.02  0.01  0.04  0.03]
悲伤           [0.03  0.72  0.05  0.02  0.18]   ← 悲伤易被误判为中性
愤怒           [0.01  0.10  0.74  0.02  0.13]
惊讶           [0.05  0.02  0.01  0.88  0.04]   ← 惊讶识别率高
中性           [0.03  0.12  0.06  0.02  0.77]
```

常见混淆规律：
- **悲伤 ↔ 中性**：面部肌肉放松程度相似，强度弱时难以区分
- **愤怒 ↔ 悲伤**：眉眼区域存在相似收缩模式
- **快乐**：嘴角上扬特征明显，通常识别率最高
- **惊讶**：眼部睁大 + 嘴部张开，特征独特，准确率较高

---

## 10. 部署层：API 与 GUI

### 10.1 FastAPI REST 接口（`app/api.py`）

```
POST /predict
  ├── Query: checkpoint (str) — 模型文件路径
  ├── Query: arch (str, optional) — 骨干网络名称
  ├── Query: tta (str, default="none") — TTA 策略
  └── Body: file (multipart/form-data) — 图片文件

响应（JSON）：
{
  "label": "快乐",
  "label_index": 0,
  "confidence": 0.932,
  "tta": "none",
  "probabilities": {
    "快乐": 0.932,
    "悲伤": 0.021,
    "愤怒": 0.015,
    "惊讶": 0.018,
    "中性": 0.014
  }
}
```

**临时文件处理流程**：
```python
with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
    tmp.write(await file.read())        # 写入上传的字节流
try:
    return predict_image(tmp.name, ...)
finally:
    Path(tmp.name).unlink(missing_ok=True)  # 推理后立即删除临时文件
```

### 10.2 Gradio GUI（`app/gui.py`）

支持两种模式：

```
单模型模式：  python -m app.gui --checkpoint path/to/best_model.pt
集成模式：   python -m app.gui --ensemble-checkpoint ckpt1.pt::1.0 \
                              --ensemble-checkpoint ckpt2.pt::1.2
```

界面结构：
```
┌─────────────────────────────────────────┐
│  FER2013 Expression Classifier          │
├───────────────────┬─────────────────────┤
│                   │  预测结果：快乐      │
│   上传人脸图片    │  confidence: 93.2%  │
│   [拖拽区域]      ├─────────────────────┤
│                   │  概率分布：         │
│                   │  快乐  ████████ 93% │
│                   │  悲伤  █ 2%         │
│                   │  ...               │
└───────────────────┴─────────────────────┘
```

---

## 11. 完整数据流图

```
fer2013.csv
    │
    ▼
FER2013CsvDataset
    │  pixels → 48×48 灰度 → RGB → Resize(224) → Augment → Normalize
    ▼
DataLoader（可选 WeightedRandomSampler）
    │
    ▼
┌───────────────────────────────────────────────────────┐
│                    训练循环（每 Epoch）                  │
│                                                       │
│  batch (images, labels)                               │
│      │                                                │
│      ├── [可选] MixUp / CutMix → 混合图像 + 混合标签  │
│      │                                                │
│      ▼                                                │
│  骨干网络（ResNet18 / MobileNetV2 / ...）              │
│      │                                                │
│      ▼                                                │
│  logits (B×5)                                        │
│      │                                                │
│      ▼                                                │
│  CrossEntropyLoss（可选 class_weight, label_smooth）   │
│      │                                                │
│      ▼                                                │
│  loss.backward() → optimizer.step()                  │
│      │                                                │
│      ▼                                                │
│  EMA.update(model)   ← 更新影子模型                    │
│                                                       │
└───────────────────────────────────────────────────────┘
    │
    ▼
验证集评估（使用 EMA 权重）
    │
    ├── val_acc > best → 保存 best_model.pt
    └── 否则 patience_counter++，若超限则 Early Stop
    │
    ▼
测试集最终评估（可选 TTA）
    │
    ▼
输出产物：
  ├── best_model.pt          ← 模型权重
  ├── metrics.json           ← 准确率/F1 等指标
  ├── confusion_matrix.png   ← 混淆矩阵热力图
  ├── training_curves.png    ← Loss & Accuracy 曲线
  ├── classification_report.txt
  └── history.json           ← 每 epoch 详细记录
```

---

## 12. 关键超参数速查

| 参数 | 默认值 | 推荐范围 | 作用 |
|------|--------|---------|------|
| `--arch` | `resnet18` | resnet18/efficientnet_b0 | 骨干网络选择 |
| `--epochs` | 20 | 20~40 | 训练轮数 |
| `--batch-size` | 128 | 64~256 | mini-batch 大小 |
| `--lr` | 3e-4 | 1e-4~5e-4 | AdamW 初始学习率 |
| `--weight-decay` | 1e-4 | 1e-4~5e-4 | L2 正则化 |
| `--augment` | off | — | 开启基础数据增强 |
| `--strong-augment` | off | — | 开启强数据增强 |
| `--balanced-loss` | off | — | 类别加权损失 |
| `--label-smoothing` | 0.0 | 0.05~0.1 | 标签平滑 |
| `--mixup-alpha` | 0.0 | 0.1~0.2 | MixUp 混合强度 |
| `--cutmix-alpha` | 0.0 | 0.3~0.5 | CutMix 混合强度 |
| `--ema-decay` | 0.0 | 0.999 | EMA 衰减系数 |
| `--warmup-epochs` | 0 | 2~5 | 学习率预热轮数 |
| `--patience` | 0 | 5~10 | 早停等待轮数 |
| `--test-tta` | `none` | hflip/fourcrop | 测试时增强 |

### 高精度推荐配置

```powershell
python -m src.train `
  --csv data/fer2013.csv `
  --arch efficientnet_b0 `
  --epochs 40 `
  --batch-size 96 `
  --lr 0.0002 `
  --weight-decay 0.0002 `
  --balanced-loss `
  --strong-augment `
  --label-smoothing 0.05 `
  --mixup-alpha 0.15 `
  --cutmix-alpha 0.5 `
  --ema-decay 0.999 `
  --warmup-epochs 3 `
  --test-tta hflip `
  --amp `
  --patience 8
```

---

*文档由 Claude Code 自动生成，基于对 `D:\face` 项目全量源代码的静态分析。*
