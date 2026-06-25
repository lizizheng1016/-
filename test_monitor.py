"""
模拟训练脚本 - 用于测试监控平台（无需真实数据集）
快速验证可视化效果
"""
import time
import random
import requests
from datetime import datetime


def simulate_training(
    epochs=10,
    monitor_url="http://localhost:8765/training/metrics",
    delay_per_epoch=2
):
    """
    模拟训练过程，推送模拟数据到监控平台

    Args:
        epochs: 模拟训练轮数
        monitor_url: 监控服务器地址
        delay_per_epoch: 每个epoch间隔秒数
    """

    print("=" * 60)
    print("模拟训练启动 - 测试监控平台")
    print("=" * 60)
    print(f"总轮数: {epochs}")
    print(f"监控地址: {monitor_url}")
    print(f"每轮间隔: {delay_per_epoch}s")
    print("=" * 60)
    print()

    # 初始值
    train_loss = 1.5
    val_loss = 1.6
    train_acc = 0.25
    val_acc = 0.23
    lr = 0.0003

    start_time = time.time()

    for epoch in range(1, epochs + 1):
        epoch_start = time.time()

        # 模拟训练过程（损失下降，准确率上升）
        train_loss *= random.uniform(0.85, 0.95)
        val_loss *= random.uniform(0.87, 0.96)
        train_acc = min(0.95, train_acc + random.uniform(0.02, 0.05))
        val_acc = min(0.93, val_acc + random.uniform(0.015, 0.045))

        # 学习率衰减（模拟 ReduceLROnPlateau）
        if epoch % 4 == 0:
            lr *= 0.5

        # 添加一些波动
        train_loss += random.uniform(-0.02, 0.02)
        val_loss += random.uniform(-0.03, 0.03)
        train_acc += random.uniform(-0.01, 0.01)
        val_acc += random.uniform(-0.015, 0.015)

        # 确保合理范围
        train_loss = max(0.1, train_loss)
        val_loss = max(0.1, val_loss)
        train_acc = max(0.0, min(1.0, train_acc))
        val_acc = max(0.0, min(1.0, val_acc))

        # 模拟训练时间
        time.sleep(delay_per_epoch)

        epoch_time = time.time() - epoch_start
        total_time = time.time() - start_time

        # 构建指标数据
        metrics_data = {
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "train_acc": round(train_acc, 4),
            "val_loss": round(val_loss, 4),
            "val_acc": round(val_acc, 4),
            "epoch_time": round(epoch_time, 2),
            "total_time": round(total_time, 2),
            "lr": lr,
            "timestamp": datetime.now().isoformat()
        }

        # 推送到监控服务器
        try:
            response = requests.post(monitor_url, json=metrics_data, timeout=2)
            if response.status_code == 200:
                print(f"[OK] Epoch {epoch:2d}/{epochs} | "
                      f"Train Loss: {train_loss:.4f} | "
                      f"Val Loss: {val_loss:.4f} | "
                      f"Train Acc: {train_acc:.4f} | "
                      f"Val Acc: {val_acc:.4f} | "
                      f"LR: {lr:.2e}")
            else:
                print(f"[WARN] Epoch {epoch} 推送失败: HTTP {response.status_code}")
        except requests.exceptions.ConnectionError:
            print(f"[ERROR] Epoch {epoch} 推送失败: 无法连接到监控服务器")
            print(f"   请确保监控服务器正在运行: python monitor_server.py")
            break
        except Exception as e:
            print(f"[ERROR] Epoch {epoch} 推送失败: {e}")

    print()
    print("=" * 60)
    print("[OK] 模拟训练完成！")
    print("=" * 60)
    print(f"总耗时: {total_time:.1f}s")
    print(f"最终验证准确率: {val_acc:.2%}")
    print(f"最终验证损失: {val_loss:.4f}")
    print()


if __name__ == "__main__":
    import argparse
    import sys

    # 设置 UTF-8 输出（Windows 兼容性）
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

    parser = argparse.ArgumentParser(description="模拟训练 - 测试监控平台")
    parser.add_argument("--epochs", type=int, default=15, help="模拟训练轮数")
    parser.add_argument("--delay", type=float, default=2.0, help="每轮间隔秒数")
    parser.add_argument("--url", type=str,
                       default="http://localhost:8765/training/metrics",
                       help="监控服务器地址")
    parser.add_argument("--no-prompt", action="store_true", help="跳过提示直接开始")

    args = parser.parse_args()

    if not args.no_prompt:
        print()
        print("[提示] 请先启动监控服务器")
        print("   命令: python monitor_server.py")
        print("   然后访问: http://localhost:8765")
        print()
        input("按 Enter 键开始模拟训练...")
        print()

    simulate_training(
        epochs=args.epochs,
        monitor_url=args.url,
        delay_per_epoch=args.delay
    )
