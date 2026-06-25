# FER2013 数据预处理全流程分析

> 对应项目：`D:\face`  
> 涉及文件：`download_dataset.py` · `download_real_fer2013.py` · `scripts/check_dataset.py` · `scripts/check_image_folders.py` · `scripts/make_demo_fer2013.py` · `scripts/find_noisy_fer2013.py` · `src/dataset.py`

---

## 目录

1. [预处理总览](#1-预处理总览)
2. [阶段一：数据获取](#2-阶段一数据获取)
3. [阶段二：数据检查与验证](#3-阶段二数据检查与验证)
4. [阶段三：演示数据集生成](#4-阶段三演示数据集生成)
5. [阶段四：标签清洗（噪声检测）](#5-阶段四标签清洗噪声检测)
6. [阶段五：运行时图像预处理](#6-阶段五运行时图像预处理)
7. [预处理前后数据对比](#7-预处理前后数据对比)
8. [各阶段产物汇总](#8-各阶段产物汇总)

---

## 1. 预处理总览

本项目数据预处理分为**两个维度**：

```
离线预处理（一次性）                    在线预处理（每次训练）
────────────────────                  ─────────────────────
① 数据下载                             ⑤ 像素解析
② 数据完整性检查                        ⑤ 灰度 → RGB 转换
③ 演示数据生成（可选）                   ⑤ 图像缩放
④ 噪声标签检测 & 清洗                   ⑤ 数据增强
                                       ⑤ Tensor 化 + 归一化
```

**完整流程图**：

```
Kaggle 原始 CSV
      │
      ▼
download_dataset.py ──────────────► data/fer2013.csv
      │                                    │
      │                            check_dataset.py（检查结构）
      │                                    │
      │                            find_noisy_fer2013.py（噪声检测）
      │                                    │
      │                                    ▼
      │                            data/fer2013_cleaned.csv
      │                            reports/noisy_train_candidates.csv
      │
      ▼
训练时 FER2013CsvDataset
      │
      ▼
像素解析 → 灰度图 → RGB → 缩放 → 增强 → Tensor → 归一化
      │
      ▼
DataLoader → 模型训练
```

---

## 2. 阶段一：数据获取

### 2.1 主下载脚本（`download_dataset.py`）

从 Kaggle 用户 `msambare` 的仓库下载标准 FER2013 CSV：

```python
path = kagglehub.dataset_download("msambare/fer2013")
# 自动在缓存中查找已下载版本，否则从网络拉取

# 递归搜索 fer2013.csv
for root, dirs, files in os.walk(path):
    if "fer2013.csv" in files:
        source_csv = os.path.join(root, "fer2013.csv")

# 复制到项目 data 目录
shutil.copy2(source_csv, "data/fer2013.csv")
```

### 2.2 备用下载脚本（`download_real_fer2013.py`）

从另一个 Kaggle 源（`deadskull7/fer2013`）下载，并**自动备份旧文件**：

```python
# 备份已有文件（防覆盖）
if os.path.exists("data/fer2013.csv"):
    shutil.copy2("data/fer2013.csv", "data/fer2013_demo_backup.csv")

# 下载并覆盖
path = kagglehub.dataset_download("deadskull7/fer2013")
shutil.copy2(source_csv, "data/fer2013.csv")

# 下载后验证
size_mb = os.path.getsize(target_csv) / (1024 * 1024)   # 校验文件大小
line_count = sum(1 for line in open(target_csv)) - 1     # 统计行数
```

**下载后的文件保护逻辑**：

```
首次下载                    再次下载（备用脚本）
─────────────               ───────────────────────────────
data/fer2013.csv            data/fer2013_demo_backup.csv  ← 旧文件备份
                            data/fer2013.csv              ← 新文件覆盖
```

### 2.3 CSV 文件结构

FER2013 标准 CSV 包含三列：

| 列名 | 类型 | 示例 | 说明 |
|------|------|------|------|
| `emotion` | int | `3` | 原始情绪标签（0~6） |
| `pixels` | str | `"70 80 82 ..."` | 2304 个空格分隔的像素值 |
| `Usage` | str | `"Training"` | 数据集划分标识 |

**FER2013 完整规模**：

| Usage | 行数 |
|-------|------|
| Training | ~28,709 |
| PublicTest | ~3,589 |
| PrivateTest | ~3,589 |
| **合计** | **~35,887** |

---

## 3. 阶段二：数据检查与验证

### 3.1 CSV 检查（`scripts/check_dataset.py`）

运行命令：
```powershell
python scripts/check_dataset.py --csv data/fer2013.csv
```

脚本逐项验证：

```python
# ① 文件存在性检查
csv_path = Path(args.csv)
if not csv_path.exists():
    raise FileNotFoundError(...)

# ② 必要字段检查
required = {"emotion", "pixels", "Usage"}
missing = required.difference(df.columns)
if missing:
    print(f"Missing required columns: {sorted(missing)}")

# ③ 按 Usage 统计行数
print(df["Usage"].value_counts().sort_index())

# ④ 按 emotion 统计类别分布（含原始标签名）
for label_id, count in emotion_counts.items():
    name = FER2013_LABELS.get(label_id, "Unknown")
    print(f"{label_id} ({name}): {count}")

# ⑤ 项目实际使用的五类行数
five_class = df[df["emotion"].isin([0, 3, 4, 5, 6])]
print(f"Five-class rows used: {len(five_class)}")

# ⑥ 规模预警
if len(df) < 5000:
    print("WARNING: 数据量不足，不适合正式课程报告")
if len(df) == 60:
    print("WARNING: 这是 make_demo_fer2013.py 生成的演示数据集")
```

**示例输出**：
```
File: data/fer2013.csv
Rows: 35887
Columns: ['emotion', 'pixels', 'Usage']

Usage split counts:
PrivateTest    3589
PublicTest     3589
Training      28709

Emotion counts:
0 (Angry):    4953
1 (Disgust):   547
2 (Fear):     5121
3 (Happy):    8989
4 (Sad):      6077
5 (Surprise):  4002
6 (Neutral):  6198

Five-class rows used by this project: 30219
```

### 3.2 图像文件夹检查（`scripts/check_image_folders.py`）

当使用图像文件夹格式（而非 CSV）时，验证每个类别目录是否存在且非空：

```python
FIVE_CLASSES = ["happy", "sad", "angry", "surprise", "neutral"]
IGNORED_CLASSES = ["disgust", "fear"]

for split in ["train", "test"]:
    for name in FIVE_CLASSES:
        count = count_images(root / split / name)   # 统计图片数
    ignored = sum(count_images(root / split / name)
                  for name in IGNORED_CLASSES)      # 统计被忽略的类
```

**期望目录结构**：
```
data/
├── train/
│   ├── happy/      ← *.jpg / *.png
│   ├── sad/
│   ├── angry/
│   ├── surprise/
│   ├── neutral/
│   ├── disgust/    ← 存在但被项目忽略
│   └── fear/       ← 存在但被项目忽略
└── test/
    └── ...（同上）
```

---

## 4. 阶段三：演示数据集生成

### 4.1 用途

`scripts/make_demo_fer2013.py` 生成一个**极小的合成数据集**（默认每类 60 张，共 300 行），不依赖真实数据，用于：
- 快速验证代码流程（无需下载完整 FER2013）
- CI / 单元测试
- 课程环境离线演示

### 4.2 合成人脸生成原理

用纯数学绘制极简符号化人脸（48×48 像素）：

```
底层：深色随机噪声背景（灰度 15~35）
  │
  ▼
圆形脸轮廓（半径≈18，灰度≈160）
  │
  ▼
两个眼睛（小黑点 dot）
  │
  ▼
鼻子（短竖线 line）
  │
  ▼
根据标签绘制嘴型：
  happy   → 上凸弧线（嘴角上扬：y = 31 + 0.05·dx²）
  sad     → 下凸弧线（嘴角下垂：y = 36 - 0.05·dx²）
  angry   → 直线嘴 + 八字眉（line 向内倾斜）
  surprise→ 张大的椭圆嘴（dot 半径 r=5）
  neutral → 水平直线嘴
```

**快乐 vs 悲伤嘴型对比（抛物线方向相反）**：

```
快乐（上凸）：    悲伤（下凸）：
    ___               ‾‾‾
   /   \             \   /
  (嘴角上扬)          (嘴角下垂)

数学公式：
  快乐：y = 31 + 0.05 × dx²  （开口向上，在图像坐标中底部显示）
  悲伤：y = 36 - 0.05 × dx²  （开口向下）
```

### 4.3 数据集划分

```python
def usage_for_index(i, per_class):
    ratio = i / per_class
    if ratio < 0.7:   return "Training"    # 前 70%
    if ratio < 0.9:   return "PublicTest"  # 中 20%
    return "PrivateTest"                   # 后 10%
```

生成结果（per_class=60 时）：

```
每类：  Training=42  PublicTest=12  PrivateTest=6
五类：  Training=210 PublicTest=60  PrivateTest=30  共 300 行
```

---

## 5. 阶段四：标签清洗（噪声检测）

这是项目**最核心的离线预处理环节**，使用已训练好的模型回过头检测训练集中的噪声标签。

### 5.1 噪声检测思路

FER2013 是众包标注数据集，存在大量**主观性标注错误**（例如：某张"悲伤"图片，实际上更像"中性"）。

检测策略：
> **如果一个训练样本的标注标签与模型高置信度预测结果不一致，且模型置信度极高，则认为该样本可能是噪声。**

```
训练样本 (image, label=sad)
        │
        ▼
    已训练模型
        │
        ▼
预测结果：neutral  confidence=0.987  margin=0.974
        │
        ▼
pred ≠ label  AND  confidence ≥ 0.88  AND  margin ≥ 0.25
        │
        ▼
    ─► 标记为噪声候选
```

### 5.2 双重阈值过滤（`scripts/find_noisy_fer2013.py`）

```python
if (pred != target                      # 预测与标注不一致
    and confidence >= args.confidence   # 模型置信度高（默认 0.88）
    and margin >= args.margin):         # 置信度优势明显（默认 0.25）
    # 记录为噪声候选
```

**两个阈值的含义**：

| 阈值 | 参数 | 默认值 | 作用 |
|------|------|--------|------|
| `confidence` | `--confidence` | 0.88 | 模型对其预测的最高概率 ≥ 0.88 |
| `margin` | `--margin` | 0.25 | 第一名概率 - 第二名概率 ≥ 0.25 |

只有**同时满足两个条件**才认定为噪声：

```
confidence=0.50, margin=0.01  →  模型本身不确定，不算噪声
confidence=0.90, margin=0.05  →  虽然高置信，但第二名接近，有歧义，不算
confidence=0.99, margin=0.97  →  模型极度确信是另一类 → 很可能是噪声标签
```

### 5.3 使用 TTA 提升检测可靠性

噪声检测时默认使用 `hflip` TTA，让模型对翻转图也看一遍，减少单次预测的随机性：

```python
logits = predict_logits(model, images, tta="hflip")
# 等价于：logits = (model(x) + model(flip(x))) / 2
```

### 5.4 实际检测结果（`reports/noisy_train_candidates.csv`）

节选真实检测到的噪声候选（按置信度降序）：

| 原始索引 | 标注标签 | 模型预测 | 置信度 | 置信度差值 |
|---------|---------|---------|--------|-----------|
| 28479 | sad（悲伤） | angry（愤怒） | 98.77% | 0.9771 |
| 18315 | angry（愤怒） | sad（悲伤） | 98.74% | 0.9754 |
| 7081 | sad（悲伤） | neutral（中性） | 98.67% | 0.9745 |
| 6521 | sad（悲伤） | angry（愤怒） | 98.63% | 0.9734 |
| 10157 | happy（快乐） | neutral（中性） | 97.74% | 0.9656 |

**规律分析**：

```
最常见的噪声类型：
  sad → neutral    最多  （悲伤被误标为中性，或反过来）
  sad → angry      较多  （低强度悲伤 vs 眉头紧皱愤怒）
  happy → neutral  较多  （微笑被标为中性？或标注不一致）
  angry → sad      少量
```

### 5.5 生成干净数据集

```python
# 从完整数据集中删除噪声行（按 original_index）
cleaned_df = full_df.drop(index=report["original_index"].tolist())
cleaned_df.to_csv("data/fer2013_cleaned.csv", index=False)
```

**使用清洗后数据集训练**：

```powershell
python -m src.train --csv data/fer2013_cleaned.csv --arch resnet18 ...
```

### 5.6 完整噪声检测流程图

```
data/fer2013.csv
      │
      ▼
过滤出训练集（Usage=="Training"）& 五类样本
      │
      ▼
FER2013RowsDataset（保留 original_index 用于回溯）
      │
      ▼
DataLoader（batch_size=256）
      │
      ▼
已训练模型（需要先完成基础训练）
      │  predict_logits(..., tta="hflip")
      │
      ▼
softmax → topk(2)  取 top1 和 top2 概率
      │
      ▼
双重阈值筛选：
  pred ≠ label  AND  confidence ≥ 0.88  AND  margin ≥ 0.25
      │
      ├── 是 → 记录到 noisy_train_candidates.csv
      └── 否 → 保留
      │
      ▼
reports/noisy_train_candidates.csv   （人工可审查）
data/fer2013_cleaned.csv             （自动删除噪声行后的干净数据）
```

---

## 6. 阶段五：运行时图像预处理

这是每次训练/推理时都会执行的**在线预处理**，在 `src/dataset.py` 的 `__getitem__` 和 `build_transforms` 中实现。

### 6.1 CSV 模式像素解析（`FER2013CsvDataset.__getitem__`）

```python
row = self.df.iloc[index]

# Step 1：字符串 → numpy 数组
pixels = np.fromstring(row["pixels"], dtype=np.uint8, sep=" ")
# 输入："70 80 82 95 ..."  输出：np.array([70, 80, 82, 95, ...]) 共 2304 个元素

# Step 2：验证像素数量
if pixels.size != 48 * 48:          # 必须是 2304 个像素
    raise ValueError(f"Bad pixel count: {pixels.size}")

# Step 3：一维 → 二维灰度矩阵
image = pixels.reshape(48, 48)      # shape: (48, 48)

# Step 4：灰度 → PIL Image（L 模式 = 8bit 灰度）
image = Image.fromarray(image, mode="L")

# Step 5：灰度 → RGB（三通道复制）
image = image.convert("RGB")
# 每个像素 [g] → [g, g, g]，形状变为 (48, 48, 3)
```

**为什么要转 RGB？**

```
预训练权重来自 ImageNet（自然彩色图）
                ↓
卷积核第一层期望 3 个通道输入
                ↓
灰度图只有 1 个通道 → 必须复制为 3 通道
                ↓
复制后的像素值：R=G=B=原始灰度值（无色彩信息，但维度匹配）
```

### 6.2 图像文件夹模式（`FER2013ImageFolderDataset.__getitem__`）

```python
path, target = self.samples[index]
image = Image.open(path).convert("RGB")   # 直接 open + 强制转 RGB
```

### 6.3 图像变换流水线（`build_transforms`）

**训练集变换**（以强增强为例）：

```
原始 PIL RGB 图（任意尺寸）
          │
          ▼
Resize((224, 224))              ← 双线性插值缩放
          │
          ▼
RandomHorizontalFlip(p=0.5)     ← 50% 概率左右镜像
          │
          ▼
RandomApply([                   ← 70% 概率执行
  RandomRotation(±15°)          ← 随机旋转（边缘用黑色填充）
], p=0.7)
          │
          ▼
RandomAffine(                   ← 随机仿射变换（始终执行）
  degrees=0,
  translate=(0.1, 0.1),         ← 水平/垂直各最多平移 10%
  scale=(0.9, 1.12),            ← 缩放比例 90%~112%
  shear=4                       ← 错切角度 ±4°
)
          │
          ▼
RandomPerspective(              ← 20% 概率透视变换
  distortion_scale=0.12,        ← 畸变强度
  p=0.2
)
          │
          ▼
ColorJitter(                    ← 颜色抖动（对灰度图只影响亮度/对比度）
  brightness=0.2,
  contrast=0.2
)
          │
          ▼
RandomGrayscale(p=0.08)         ← 8% 概率随机转为"灰度"（仍是 3 通道）
          │
          ▼
ToTensor()                      ← PIL [0,255] → torch.Tensor [0.0, 1.0]
          │                        shape: (H,W,C) → (C,H,W) = (3,224,224)
          ▼
Normalize(                      ← 按 ImageNet 统计量标准化
  mean=[0.485, 0.456, 0.406],
  std=[0.229, 0.224, 0.225]
)
          │
          ▼
最终输出：torch.Tensor, shape=(3, 224, 224), dtype=float32
```

**验证/测试集变换**（无随机性）：

```
原始图 → Resize(224×224) → ToTensor() → Normalize → 输出
```

### 6.4 归一化的数学细节

```
归一化公式：
  output[c] = (input[c] - mean[c]) / std[c]

代入 ImageNet 参数：
  R 通道：(x - 0.485) / 0.229
  G 通道：(x - 0.456) / 0.224
  B 通道：(x - 0.406) / 0.225

对于灰度转 RGB 的图（R=G=B=g）：
  各通道归一化后的值略有不同（因为 mean/std 各通道不同）
  这是正常的，实践中仍有效
```

### 6.5 各增强方式的作用与依据

| 增强方式 | 目的 | 对表情识别的合理性 |
|---------|------|-----------------|
| 水平翻转 | 增加左右姿态多样性 | ✅ 表情左右对称 |
| 随机旋转 ±15° | 模拟头部倾斜 | ✅ 拍摄角度常有倾斜 |
| 随机平移 10% | 模拟人脸在画面中的位置偏移 | ✅ 人脸定位不总居中 |
| 随机缩放 90~112% | 模拟远近距离 | ✅ 人脸大小与距离相关 |
| ColorJitter | 模拟光照变化 | ✅ 亮度/对比度差异大 |
| 透视变换 | 模拟轻微的俯仰角 | ⚠️ 适度，过大破坏面部结构 |
| RandomGrayscale 8% | 防止模型依赖颜色 | ✅ 表情无关颜色 |
| MixUp/CutMix | 决策边界平滑，防过拟合 | ⚠️ 可能混淆面部语义区域 |

---

## 7. 预处理前后数据对比

### 7.1 类别分布变化

**原始 FER2013（7类）→ 项目使用（5类）**：

```
原始类别    原始数量    处理方式
─────────────────────────────────────────
Happy      8,989     ✅ 保留 → 类别 0（快乐）
Sad        6,077     ✅ 保留 → 类别 1（悲伤）
Angry      4,953     ✅ 保留 → 类别 2（愤怒）
Surprise   4,002     ✅ 保留 → 类别 3（惊讶）
Neutral    6,198     ✅ 保留 → 类别 4（中性）
─────────────────────────────────────────
Disgust      547     ❌ 丢弃（数量极少，易混淆）
Fear       5,121     ❌ 丢弃（与悲伤高度相似）
─────────────────────────────────────────
合计      35,887     五类合计：30,219
```

### 7.2 训练集类别不均衡程度

```
快乐（Happy）    ████████████████  7,215
中性（Neutral）  █████████████     4,965
悲伤（Sad）      ████████████      4,830
愤怒（Angry）    ████████          3,995
惊讶（Surprise）  ██████           3,171

最多（快乐）: 7,215 vs 最少（惊讶）: 3,171  →  比例约 2.3:1
```

这种不均衡就是项目中类别平衡策略（`--balanced-loss` / `--balanced-sampler`）的动机。

### 7.3 清洗后效果

项目实际检测到约 **47 条**高置信度噪声样本（见 `reports/noisy_train_candidates.csv`），主要集中在：

```
sad → neutral   约 40% 的噪声（悲伤标注实为中性）
happy → neutral  约 25%（低强度微笑被标为中性）
sad → angry      约 15%（悲伤与愤怒混淆）
其他             约 20%
```

---

## 8. 各阶段产物汇总

| 产物文件 | 生成来源 | 用途 |
|---------|---------|------|
| `data/fer2013.csv` | `download_dataset.py` | 主训练数据（原始） |
| `data/fer2013_demo_backup.csv` | `download_real_fer2013.py` | 旧版备份 |
| `data/demo_fer2013.csv` | `scripts/make_demo_fer2013.py` | 合成演示数据 |
| `data/fer2013_cleaned.csv` | `scripts/find_noisy_fer2013.py` | 去噪后的训练数据 |
| `reports/noisy_train_candidates.csv` | `scripts/find_noisy_fer2013.py` | 噪声候选记录（可人工审查） |

### 推荐使用顺序

```
1. python download_dataset.py             # 下载数据
2. python scripts/check_dataset.py        # 验证完整性
3. python -m src.train --csv data/fer2013.csv ...   # 基础训练（得到初始模型）
4. python scripts/find_noisy_fer2013.py \
     --checkpoint outputs/xxx/best_model.pt         # 噪声检测 & 生成清洗版
5. python -m src.train --csv data/fer2013_cleaned.csv ...  # 用干净数据重新训练
```

---

*本文档针对 `D:\face` 项目数据预处理全链路生成，涵盖离线清洗与在线变换两个维度。*
