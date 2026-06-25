"""
TensorFlow 训练脚本 - 带实时可视化监控
支持 WebSocket 推送训练指标到前端
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, models, optimizers
from tensorflow.keras.callbacks import Callback
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight

import requests

from .config import CLASS_NAMES_EN, FER2013_TO_5CLASS, NUM_CLASSES


class RealtimeMonitorCallback(Callback):
    """实时监控回调 - 推送训练指标到可视化服务器"""

    def __init__(
        self,
        monitor_url: str = "http://localhost:8765/training/metrics",
        run_config: dict | None = None,
        timeout: float = 2.0,
    ):
        super().__init__()
        self.monitor_url = monitor_url
        self.base_url = monitor_url.rsplit("/", 2)[0]
        self.run_config = run_config or {}
        self.timeout = timeout
        self.epoch_start_time = None
        self.training_start_time = time.time()

    def on_train_begin(self, logs=None):
        self.training_start_time = time.time()
        payload = {
            "framework": "TensorFlow",
            **self.run_config,
        }
        self._post(f"{self.base_url}/start", payload)

    def on_train_end(self, logs=None):
        payload = {
            "status": "finished",
            "total_time": round(time.time() - self.training_start_time, 2),
        }
        self._post(f"{self.base_url}/end", payload)

    def on_epoch_begin(self, epoch, logs=None):
        self.epoch_start_time = time.time()

    def on_epoch_end(self, epoch, logs=None):
        if logs is None:
            return

        epoch_time = time.time() - (self.epoch_start_time or time.time())
        total_time = time.time() - self.training_start_time

        metrics_data = {
            "epoch": epoch + 1,
            "total_epochs": self.params.get("epochs"),
            "train_loss": _safe_float(logs.get("loss")),
            "train_acc": _safe_float(logs.get("accuracy")),
            "val_loss": _safe_float(logs.get("val_loss")),
            "val_acc": _safe_float(logs.get("val_accuracy")),
            "epoch_time": round(epoch_time, 2),
            "total_time": round(total_time, 2),
            "lr": _current_lr(self.model.optimizer),
        }

        if self._post(self.monitor_url, metrics_data):
            print(f"✓ 已推送 Epoch {epoch + 1} 指标到可视化平台")

    def on_train_batch_end(self, batch, logs=None):
        """批次级别监控（可选）。"""
        if logs and batch % 50 == 0:
            batch_data = {
                "batch": batch,
                "loss": _safe_float(logs.get("loss")),
                "accuracy": _safe_float(logs.get("accuracy")),
            }
            self._post(self.monitor_url.replace("/metrics", "/batch"), batch_data, quiet=True)

    def _post(self, url: str, payload: dict, quiet: bool = False) -> bool:
        try:
            response = requests.post(url, json=payload, timeout=self.timeout)
            return response.status_code == 200
        except Exception as e:
            if not quiet:
                print(f"⚠ 推送指标失败: {e}")
            return False


def _safe_float(value):
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _current_lr(optimizer):
    try:
        return float(keras.backend.get_value(optimizer.learning_rate))
    except Exception:
        return None


def load_fer2013_data(csv_path: str, test_size: float = 0.2, seed: int = 42):
    """加载 FER2013 数据集"""
    print(f"📂 加载数据集: {csv_path}")

    df = pd.read_csv(csv_path)

    # 映射到5类
    df_filtered = df[df["emotion"].isin(FER2013_TO_5CLASS.keys())].copy()
    df_filtered["emotion_5class"] = df_filtered["emotion"].map(FER2013_TO_5CLASS)

    # 解析像素数据
    pixels = df_filtered["pixels"].apply(lambda x: np.array(x.split(), dtype=np.uint8))
    images = np.stack(pixels.values).reshape(-1, 48, 48, 1)  # (N, 48, 48, 1)
    labels = df_filtered["emotion_5class"].values

    print(f"✓ 数据加载完成: {len(images)} 张图像")
    print(f"✓ 类别分布: {np.bincount(labels)}")

    # 划分训练集和验证集
    X_train, X_val, y_train, y_val = train_test_split(
        images, labels, test_size=test_size, random_state=seed, stratify=labels
    )

    return X_train, X_val, y_train, y_val


def create_resnet50_model(input_shape=(224, 224, 3), num_classes=NUM_CLASSES, pretrained: bool = False):
    """创建 ResNet50 模型（TensorFlow 版本）"""
    base_model = keras.applications.ResNet50(
        include_top=False,
        weights="imagenet" if pretrained else None,
        input_shape=input_shape,
        pooling="avg"
    )

    # 冻结前80%的层
    freeze_until = int(len(base_model.layers) * 0.8)
    for layer in base_model.layers[:freeze_until]:
        layer.trainable = False

    # 构建完整模型
    model = models.Sequential([
        layers.Input(shape=input_shape),
        base_model,
        layers.Dropout(0.5),
        layers.Dense(256, activation="relu"),
        layers.Dropout(0.3),
        layers.Dense(num_classes, activation="softmax")
    ])

    return model


def preprocess_pipeline(image_size: int = 224, augment: bool = True):
    """数据预处理和增强流水线"""
    def preprocess_fn(image, label):
        # 归一化到 [0, 1]
        image = tf.cast(image, tf.float32) / 255.0

        # 灰度转 RGB
        if image.shape[-1] == 1:
            image = tf.image.grayscale_to_rgb(image)

        # 调整大小
        image = tf.image.resize(image, [image_size, image_size])

        # 数据增强
        if augment:
            image = tf.image.random_flip_left_right(image)
            image = tf.image.random_brightness(image, 0.2)
            image = tf.image.random_contrast(image, 0.8, 1.2)

        return image, label

    return preprocess_fn


def train_model(
    csv_path: str,
    output_dir: Path,
    epochs: int = 20,
    batch_size: int = 128,
    lr: float = 3e-4,
    image_size: int = 224,
    augment: bool = True,
    balanced_loss: bool = True,
    monitor_url: str = "http://localhost:8765/training/metrics",
    pretrained: bool = False,
):
    """训练模型主函数"""

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 加载数据
    X_train, X_val, y_train, y_val = load_fer2013_data(csv_path)

    # 创建 TensorFlow 数据集
    train_ds = tf.data.Dataset.from_tensor_slices((X_train, y_train))
    val_ds = tf.data.Dataset.from_tensor_slices((X_val, y_val))

    # 应用预处理
    preprocess_fn = preprocess_pipeline(image_size, augment=augment)
    train_ds = train_ds.map(preprocess_fn, num_parallel_calls=tf.data.AUTOTUNE)
    val_ds = val_ds.map(
        preprocess_pipeline(image_size, augment=False),
        num_parallel_calls=tf.data.AUTOTUNE
    )

    # 批处理和预取
    train_ds = train_ds.shuffle(1000).batch(batch_size).prefetch(tf.data.AUTOTUNE)
    val_ds = val_ds.batch(batch_size).prefetch(tf.data.AUTOTUNE)

    # 计算类别权重
    class_weights = None
    if balanced_loss:
        class_weights_array = compute_class_weight(
            "balanced", classes=np.unique(y_train), y=y_train
        )
        class_weights = {int(cls): float(weight) for cls, weight in zip(np.unique(y_train), class_weights_array)}
        print(f"✓ 类别权重: {class_weights}")

    # 创建模型
    print("🔨 构建 ResNet50 模型...")
    model = create_resnet50_model(input_shape=(image_size, image_size, 3), pretrained=pretrained)

    # 编译模型
    model.compile(
        optimizer=optimizers.Adam(learning_rate=lr),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"]
    )

    print(f"\n{'='*60}")
    print(f"🚀 开始训练")
    print(f"{'='*60}")
    print(f"训练样本: {len(X_train)}, 验证样本: {len(X_val)}")
    print(f"Batch Size: {batch_size}, Epochs: {epochs}, LR: {lr}")
    print(f"监控地址: {monitor_url}")
    print(f"{'='*60}\n")

    # 回调函数
    callbacks = [
        RealtimeMonitorCallback(
            monitor_url,
            run_config={
                "dataset": str(csv_path),
                "output_dir": str(output_dir),
                "backbone": "ResNet50",
                "total_epochs": epochs,
                "batch_size": batch_size,
                "image_size": image_size,
                "learning_rate": lr,
                "augment": augment,
                "balanced_loss": balanced_loss,
                "pretrained": pretrained,
            },
        ),
        keras.callbacks.ModelCheckpoint(
            str(output_dir / "best_model.h5"),
            monitor="val_accuracy",
            save_best_only=True,
            verbose=1
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=3,
            min_lr=1e-7,
            verbose=1
        ),
        keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=5,
            restore_best_weights=True,
            verbose=1
        ),
        keras.callbacks.CSVLogger(str(output_dir / "training_log.csv"))
    ]

    # 训练
    history = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=epochs,
        class_weight=class_weights,
        callbacks=callbacks,
        verbose=1
    )

    # 保存最终模型
    model.save(output_dir / "final_model.h5")
    print(f"\n✓ 模型已保存到: {output_dir}")

    # 保存训练历史
    history_df = pd.DataFrame(history.history)
    history_df.to_csv(output_dir / "history.csv", index=False)

    return model, history


def main():
    parser = argparse.ArgumentParser(description="TensorFlow 训练 - 实时可视化监控")
    parser.add_argument("--csv", type=str, required=True, help="FER2013 CSV 文件路径")
    parser.add_argument("--output", type=str, default="outputs_tf", help="输出目录")
    parser.add_argument("--epochs", type=int, default=20, help="训练轮数")
    parser.add_argument("--batch-size", type=int, default=128, help="批次大小")
    parser.add_argument("--lr", type=float, default=3e-4, help="学习率")
    parser.add_argument("--image-size", type=int, default=224, help="图像大小")
    parser.add_argument("--augment", action="store_true", help="启用数据增强")
    parser.add_argument("--balanced-loss", action="store_true", help="使用类别权重")
    parser.add_argument("--pretrained", action="store_true", help="使用 ImageNet 预训练权重（首次运行可能需要联网下载）")
    parser.add_argument("--monitor-url", type=str,
                       default="http://localhost:8765/training/metrics",
                       help="监控服务器地址")

    args = parser.parse_args()

    # 设置 GPU
    gpus = tf.config.list_physical_devices("GPU")
    if gpus:
        print(f"✓ 检测到 {len(gpus)} 个 GPU")
        for gpu in gpus:
            tf.config.experimental.set_memory_growth(gpu, True)
    else:
        print("⚠ 未检测到 GPU，使用 CPU 训练")

    # 训练
    train_model(
        csv_path=args.csv,
        output_dir=Path(args.output),
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        image_size=args.image_size,
        augment=args.augment,
        balanced_loss=args.balanced_loss,
        monitor_url=args.monitor_url,
        pretrained=args.pretrained,
    )


if __name__ == "__main__":
    main()
