# 🚀 TensorFlow 训练可视化监控平台 - 快速上手指南

## ✨ 项目特色

**零配置、开箱即用的训练监控解决方案**

- 🔥 **实时可视化**: WebSocket 实时推送，毫秒级延迟
- 📊 **精美图表**: Chart.js 驱动的动态曲线
- 🎯 **智能高亮**: 自动标记最佳准确率和最低损失
- 📱 **响应式设计**: 完美适配桌面和移动端
- 🔌 **即插即用**: 训练脚本只需 3 行代码接入
- 🎨 **现代化 UI**: 渐变背景 + 动画效果

---

## 🎬 快速开始

### 方式 1: 快速测试（推荐新手）

**无需数据集，立即查看效果：**

```powershell
# Windows PowerShell
.\scripts\test_monitor_platform.ps1
```

这将自动完成：
1. ✅ 安装依赖
2. ✅ 启动监控服务器
3. ✅ 打开浏览器仪表盘
4. ✅ 运行 15 轮模拟训练（每轮 1.5 秒）

**你将看到：**
- 实时更新的损失曲线和准确率曲线
- 动态变化的状态栏指标
- 完整的训练历史表格

---

### 方式 2: 真实训练 + 监控

#### Step 1: 安装依赖

```bash
pip install -r requirements_tf.txt
```

**核心依赖：**
```
tensorflow>=2.15.0
fastapi>=0.110
uvicorn[standard]>=0.27
websockets>=12.0
```

#### Step 2: 启动监控服务器

```bash
# Python 直接启动
python monitor_server.py

# 或使用脚本（推荐）
.\scripts\start_training_monitor.ps1  # Windows
bash scripts/start_training_monitor.sh  # Linux/Mac
```

服务器启动后：
- 🌐 **监控仪表盘**: http://localhost:8765
- 📡 **WebSocket 端点**: ws://localhost:8765/ws
- 🔗 **API 端点**: http://localhost:8765/training/metrics

#### Step 3: 启动 TensorFlow 训练

```bash
python -m src.train_tf \
    --csv data/fer2013.csv \
    --output outputs_tf \
    --epochs 20 \
    --batch-size 128 \
    --lr 0.0003 \
    --image-size 224 \
    --augment \
    --balanced-loss \
    --monitor-url "http://localhost:8765/training/metrics"
```

#### Step 4: 打开仪表盘查看

在浏览器访问 http://localhost:8765，实时查看训练进度！

---

## 📁 文件结构

```
face/
├── 📄 monitor_server.py              # FastAPI 监控服务器
├── 📄 dashboard.html                 # 精美可视化仪表盘
├── 📄 test_monitor.py                # 模拟训练脚本（测试用）
│
├── 📂 src/
│   └── 📄 train_tf.py                # TensorFlow 训练脚本（带监控）
│
├── 📂 scripts/
│   ├── 📄 test_monitor_platform.ps1  # 快速测试脚本
│   ├── 📄 start_training_monitor.ps1 # 启动监控平台
│   ├── 📄 run_training_with_monitor.ps1  # 一键训练+监控
│   └── 📄 start_training_monitor.sh  # Linux/Mac 启动脚本
│
├── 📄 requirements_tf.txt            # TensorFlow 依赖
└── 📄 TRAINING_MONITOR_README.md     # 详细文档
```

---

## 🎨 仪表盘功能详解

### 1. 实时状态栏

顶部 6 个指标卡片：

| 指标 | 说明 | 示例 |
|------|------|------|
| **连接状态** | WebSocket 连接状态（绿灯/红灯） | ● 已连接 |
| **当前 Epoch** | 正在训练的轮数 | 12 |
| **训练损失** | 当前训练集损失 | 0.3456 |
| **验证准确率** | 当前验证集准确率 | 87.65% |
| **学习率** | 当前学习率 | 1.5e-4 |
| **训练时长** | 总训练时间 | 23m 45s |

### 2. 动态图表

**损失曲线**
- 红色线：训练损失
- 蓝色线：验证损失
- 平滑曲线，自动缩放

**准确率曲线**
- 绿色线：训练准确率
- 紫色线：验证准确率
- Y 轴自动格式化为百分比

### 3. 训练历史表格

- 📊 完整记录每个 epoch 的所有指标
- ⭐ 最佳验证准确率和最低验证损失高亮显示
- 📏 支持水平滚动（移动端友好）

### 4. 控制面板

- **🔄 刷新数据**: 从服务器重新加载历史
- **进度条**: 显示训练进度（当前/总 epochs）
- **🗑️ 清空历史**: 重置所有数据

---

## 🔧 接入自己的训练代码

### 方法 1: 使用内置回调（推荐）

```python
from src.train_tf import RealtimeMonitorCallback

# 在 model.fit() 中添加回调
history = model.fit(
    train_dataset,
    validation_data=val_dataset,
    epochs=20,
    callbacks=[
        RealtimeMonitorCallback(
            monitor_url="http://localhost:8765/training/metrics"
        )
    ]
)
```

### 方法 2: 手动推送

```python
import requests

def on_epoch_end(epoch, logs):
    metrics = {
        "epoch": epoch + 1,
        "train_loss": float(logs["loss"]),
        "train_acc": float(logs["accuracy"]),
        "val_loss": float(logs["val_loss"]),
        "val_acc": float(logs["val_accuracy"]),
        "lr": 0.0003,
        "epoch_time": 45.2,
        "total_time": 540.0
    }
    
    requests.post(
        "http://localhost:8765/training/metrics",
        json=metrics,
        timeout=2
    )
```

### 方法 3: PyTorch 适配

```python
import requests

for epoch in range(epochs):
    # 训练一个 epoch
    train_loss, train_acc = train_one_epoch(...)
    val_loss, val_acc = validate(...)
    
    # 推送指标
    requests.post("http://localhost:8765/training/metrics", json={
        "epoch": epoch + 1,
        "train_loss": train_loss,
        "train_acc": train_acc,
        "val_loss": val_loss,
        "val_acc": val_acc,
        "lr": optimizer.param_groups[0]["lr"],
        "epoch_time": epoch_duration,
        "total_time": total_duration
    })
```

---

## 🌐 API 文档

### 接收训练指标

```http
POST /training/metrics
Content-Type: application/json

{
  "epoch": 1,              // 当前轮数
  "train_loss": 0.8234,    // 训练损失
  "train_acc": 0.6543,     // 训练准确率
  "val_loss": 0.7912,      // 验证损失
  "val_acc": 0.6821,       // 验证准确率
  "lr": 0.0003,            // 学习率
  "epoch_time": 45.23,     // 本轮耗时（秒）
  "total_time": 45.23      // 总耗时（秒）
}
```

**响应：**
```json
{
  "status": "ok"
}
```

### 获取训练历史

```http
GET /history
```

**响应：**
```json
{
  "epochs": [
    {
      "epoch": 1,
      "train_loss": 0.8234,
      "val_acc": 0.6821,
      ...
    },
    ...
  ],
  "batches": []
}
```

### 重置历史数据

```http
POST /reset
```

**响应：**
```json
{
  "status": "ok",
  "message": "历史已清空"
}
```

### 健康检查

```http
GET /health
```

**响应：**
```json
{
  "status": "healthy",
  "connections": 2,
  "epochs_recorded": 15
}
```

---

## 🎯 高级功能

### 批次级别监控（可选）

如果想监控每个批次的训练进度：

```python
class RealtimeMonitorCallback(Callback):
    def on_batch_end(self, batch, logs=None):
        if batch % 50 == 0:  # 每 50 个批次推送
            batch_data = {
                "type": "batch",
                "batch": batch,
                "loss": float(logs.get("loss", 0)),
                "accuracy": float(logs.get("accuracy", 0))
            }
            requests.post(
                "http://localhost:8765/training/batch",
                json=batch_data
            )
```

### 多任务并行监控

启动多个训练任务，使用不同的输出目录：

```bash
# 终端 1
python -m src.train_tf --output outputs_tf_exp1 ...

# 终端 2
python -m src.train_tf --output outputs_tf_exp2 ...
```

所有任务的指标会推送到同一个监控页面，实时对比！

### 远程监控

监控服务器支持远程访问：

```bash
# 启动服务器并监听所有网卡
python monitor_server.py 8765

# 训练脚本指定远程地址
python -m src.train_tf --monitor-url "http://192.168.1.100:8765/training/metrics"
```

---

## 🐛 常见问题

### Q1: 页面显示"已断开"

**原因**: WebSocket 连接失败

**解决**:
```bash
# 1. 确认监控服务器正在运行
python monitor_server.py

# 2. 检查端口是否被占用
netstat -an | findstr 8765  # Windows
lsof -i :8765  # Linux/Mac

# 3. 防火墙规则
# Windows: 允许 Python 通过防火墙
# Linux: sudo ufw allow 8765
```

### Q2: 训练指标不更新

**原因**: 训练脚本未正确推送数据

**解决**:
```bash
# 1. 确认 --monitor-url 参数正确
python -m src.train_tf --monitor-url "http://localhost:8765/training/metrics"

# 2. 检查网络连接
curl -X POST http://localhost:8765/health

# 3. 查看训练脚本日志
# 应该看到 "✓ 已推送 Epoch X 指标到可视化平台"
```

### Q3: 图表显示异常

**解决**:
```bash
# 1. 刷新浏览器页面（Ctrl+R）
# 2. 清除浏览器缓存（Ctrl+Shift+Delete）
# 3. 点击页面上的"刷新数据"按钮
# 4. 打开浏览器控制台查看错误（F12）
```

### Q4: 模拟训练失败

**原因**: 依赖未安装

**解决**:
```bash
pip install fastapi uvicorn websockets requests
```

---

## ⚡ 性能优化建议

### 训练端优化

```python
# 使用异步推送，避免阻塞训练
import asyncio
import aiohttp

async def async_push_metrics(data):
    async with aiohttp.ClientSession() as session:
        await session.post(monitor_url, json=data)

# 在训练循环中
asyncio.create_task(async_push_metrics(metrics))
```

### 服务器端优化

```python
# 限制历史数据量
if len(manager.training_history) > 1000:
    manager.training_history = manager.training_history[-1000:]
```

### 前端优化

```javascript
// 使用无动画更新
chart.update('none');  // 代替 chart.update()

// 防抖动更新
let updateTimeout;
function debouncedUpdate() {
    clearTimeout(updateTimeout);
    updateTimeout = setTimeout(updateCharts, 500);
}
```

---

## 🎁 示例效果

运行快速测试后，你会看到：

```
========================================
  快速测试训练监控平台
========================================

[✓] 虚拟环境已激活
[!] 安装依赖...

========================================
  启动测试流程
========================================

[步骤 1/3] 启动监控服务器...
[步骤 2/3] 打开监控仪表盘...
[✓] 浏览器已打开
[步骤 3/3] 启动模拟训练...

🎭 模拟训练启动 - 测试监控平台
============================================================
总轮数: 15
监控地址: http://localhost:8765/training/metrics
每轮间隔: 1.5s
============================================================

✓ Epoch  1/15 | Train Loss: 1.4123 | Val Loss: 1.5234 | Train Acc: 0.2876 | Val Acc: 0.2654
✓ Epoch  2/15 | Train Loss: 1.2987 | Val Loss: 1.4123 | Train Acc: 0.3245 | Val Acc: 0.3012
✓ Epoch  3/15 | Train Loss: 1.1654 | Val Loss: 1.2876 | Train Acc: 0.3789 | Val Acc: 0.3567
...
✓ Epoch 15/15 | Train Loss: 0.2456 | Val Loss: 0.2876 | Train Acc: 0.9123 | Val Acc: 0.8876

============================================================
✓ 模拟训练完成！
============================================================
总耗时: 22.5s
最终验证准确率: 88.76%
最终验证损失: 0.2876
```

**浏览器页面会显示：**
- ✅ 绿色连接指示灯
- ✅ 实时更新的状态栏（15/15 Epochs）
- ✅ 平滑下降的损失曲线
- ✅ 持续上升的准确率曲线
- ✅ 15 行完整训练记录，最佳值高亮

---

## 🚀 下一步

1. **运行快速测试**
   ```powershell
   .\scripts\test_monitor_platform.ps1
   ```

2. **接入真实训练**
   - 将 `RealtimeMonitorCallback` 添加到你的训练代码
   - 启动监控服务器
   - 开始训练并实时查看效果

3. **自定义仪表盘**
   - 修改 `dashboard.html` 调整 UI 样式
   - 添加更多图表类型（饼图、柱状图等）
   - 集成更多监控指标（GPU 利用率、内存占用等）

---

## 📚 相关资源

- [FastAPI 官方文档](https://fastapi.tiangolo.com/)
- [Chart.js 官方文档](https://www.chartjs.org/)
- [TensorFlow 回调文档](https://www.tensorflow.org/api_docs/python/tf/keras/callbacks)
- [WebSocket 协议介绍](https://developer.mozilla.org/zh-CN/docs/Web/API/WebSocket)

---

## 🤝 贡献与反馈

如有问题或建议，欢迎提交 Issue！

**祝训练愉快！🎉**
