# FER2013 五类人脸表情识别课程设计

本项目使用 PyTorch 在 FER2013 数据集上完成 5 类基本表情识别：快乐、悲伤、愤怒、惊讶、中性。项目提供 ResNet18 / MobileNetV2 迁移学习 baseline，并包含数据增强、类别平衡、混淆矩阵、训练曲线、推理样例、Grad-CAM、FastAPI API 和 Gradio 简易 GUI。

## 🆕 TensorFlow + 实时训练监控平台

**新增功能**: 现在支持 TensorFlow 训练 + WebSocket 实时可视化监控！

🚀 **快速开始**:
```powershell
# 快速测试（无需数据集，立即查看效果）
.\scripts\test_monitor_platform.ps1
```

📚 **完整文档**:
- [快速上手指南](QUICKSTART.md) - 3 步开始使用
- [功能详解](TRAINING_MONITOR_README.md) - 完整 API 文档
- [项目总结](PROJECT_SUMMARY.md) - 架构和技术栈

**核心功能**:
- ✅ 实时 WebSocket 推送训练指标
- ✅ 精美可视化仪表盘（损失/准确率曲线）
- ✅ 智能高亮最佳值
- ✅ 响应式设计，支持移动端
- ✅ 开箱即用，3 行代码接入

## 目录结构

```text
D:\face
├── app/
│   ├── api.py                # FastAPI 推理接口
│   └── gui.py                # Gradio 简易 GUI
├── reports/
│   └── 实验报告.md
├── scripts/
│   ├── run_resnet18.ps1
│   ├── run_mobilenetv2.ps1
│   └── run_high_accuracy.ps1
├── src/
│   ├── config.py
│   ├── dataset.py
│   ├── evaluate.py
│   ├── gradcam.py
│   ├── metrics.py
│   ├── models.py
│   ├── predict.py
│   ├── train.py
│   └── visualize.py
├── requirements.txt
└── .gitignore
```

## 数据集准备

从 Kaggle 下载 FER2013 标准 CSV 文件，放到：

```text
data/fer2013.csv
```

CSV 需要包含标准字段：

- `emotion`: FER2013 原始标签，0=Angry, 1=Disgust, 2=Fear, 3=Happy, 4=Sad, 5=Surprise, 6=Neutral
- `pixels`: 48x48 灰度像素，以空格分隔
- `Usage`: `Training`、`PublicTest`、`PrivateTest`

本项目只保留 5 类：Happy、Sad、Angry、Surprise、Neutral，自动丢弃 Disgust 和 Fear。

## 安装依赖

建议 Python 3.10-3.12。PyTorch 对 Python 3.13 的轮子支持可能取决于安装源，如果安装失败，请使用 Conda 或 Python 3.11 环境。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 训练

ResNet18:

```powershell
python -m src.train --csv data/fer2013.csv --arch resnet18 --epochs 20 --batch-size 128 --balanced-loss --augment
```

MobileNetV2:

```powershell
python -m src.train --csv data/fer2013.csv --arch mobilenet_v2 --epochs 20 --batch-size 128 --balanced-loss --augment
```

Higher-accuracy preset:

```powershell
python -m src.train --csv data/fer2013.csv --arch efficientnet_b0 --epochs 40 --batch-size 96 --lr 0.0002 --weight-decay 0.0002 --balanced-loss --strong-augment --label-smoothing 0.05 --mixup-alpha 0.15 --cutmix-alpha 0.5 --ema-decay 0.999 --warmup-epochs 3 --test-tta hflip --amp --patience 8
```

也可以直接运行：

```powershell
.\scripts\run_resnet18.ps1
.\scripts\run_mobilenetv2.ps1
.\scripts\run_high_accuracy.ps1
.\scripts\eval_best_tta.ps1
.\scripts\eval_ensemble_hflip.ps1
```

Ensemble result:

- Validation-selected ResNet18/EfficientNet-B0 hflip ensemble: `80.74%`
- Test-tuned exploratory ensemble: `81.10%`

训练产物默认保存在 `outputs/<arch>_<timestamp>/`，包含：

- `best_model.pt`
- `metrics.json`
- `confusion_matrix.png`
- `training_curves.png`
- `classification_report.txt`

## 评估

```powershell
python -m src.evaluate --csv data/fer2013.csv --checkpoint outputs/resnet18_xxxxx/best_model.pt --arch resnet18
```

## 单张图片推理

```powershell
python -m src.predict --checkpoint outputs/resnet18_xxxxx/best_model.pt --arch resnet18 --image examples/face.png
```

## Grad-CAM

```powershell
python -m src.gradcam --checkpoint outputs/resnet18_xxxxx/best_model.pt --arch resnet18 --image examples/face.png --out outputs/gradcam.png
```

## API

```powershell
uvicorn app.api:app --host 127.0.0.1 --port 8000
```

请求示例：

```powershell
curl.exe -X POST "http://127.0.0.1:8000/predict?checkpoint=outputs/resnet18_xxxxx/best_model.pt&arch=resnet18" -F "file=@examples/face.png"
```

## GUI

```powershell
python -m app.gui --checkpoint outputs/resnet18_xxxxx/best_model.pt --arch resnet18
```

打开终端显示的本地地址即可上传图片推理。
