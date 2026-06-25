# TensorFlow 训练可视化监控平台

## 🚀 快速启动

### Windows 用户

**方案 1: 一键启动（训练 + 监控）**
```powershell
.\scripts\run_training_with_monitor.ps1
```

**方案 2: 分步启动**
```powershell
# 1. 启动监控平台
.\scripts\start_training_monitor.ps1

# 2. 启动训练
python -m src.train_tf --csv data/fer2013.csv --epochs 20 --batch-size 128 --augment --balanced-loss
```

### Linux/Mac 用户

```bash
# 1. 启动监控平台
bash scripts/start_training_monitor.sh

# 2. 启动训练（新终端）
python -m src.train_tf --csv data/fer2013.csv --epochs 20 --batch-size 128 --augment --balanced-loss
```

---

## 📊 功能特性

### 实时监控指标
- ✅ **Epoch 级别**: 训练损失、验证损失、准确率
- ✅ **批次级别**: 实时批次进度（可选）
- ✅ **学习率动态**: 自动学习率调整监控
- ✅ **时间统计**: 每个 epoch 耗时、总训练时长
- ✅ **Run 状态**: 训练开始/结束、总 epoch、batch size、输出目录等元数据

### 可视化图表
- 📉 **损失曲线**: Train Loss vs Val Loss
- 📈 **准确率曲线**: Train Acc vs Val Acc
- 📊 **训练历史表**: 完整训练记录
- 🎯 **最佳值高亮**: 自动标记最佳准确率和最低损失

### 技术架构
- **后端**: FastAPI + WebSocket
- **前端**: 原生 JavaScript + Chart.js
- **训练框架**: TensorFlow 2.15+
- **通信协议**: WebSocket 实时双向通信

---

## 🔧 安装依赖

```bash
# 安装 TensorFlow 版本依赖
pip install -r requirements_tf.txt
```

主要依赖：
```
tensorflow>=2.15.0
fastapi>=0.110
uvicorn[standard]>=0.27
websockets>=12.0
numpy, pandas, scikit-learn, matplotlib
```

---

## 📝 训练参数说明

```bash
python -m src.train_tf \
    --csv data/fer2013.csv \           # 数据集路径
    --output outputs_tf \              # 输出目录
    --epochs 20 \                      # 训练轮数
    --batch-size 128 \                 # 批次大小
    --lr 0.0003 \                      # 学习率
    --image-size 224 \                 # 图像尺寸
    --augment \                        # 启用数据增强
    --balanced-loss \                  # 使用类别权重平衡
    --pretrained \                     # 可选：使用 ImageNet 预训练权重
    --monitor-url http://localhost:8765/training/metrics  # 监控服务器地址
```

默认不会下载 ImageNet 权重，方便离线环境快速启动；需要迁移学习时再加 `--pretrained`。

---

## 🖥️ 监控平台使用

### 访问地址
- **监控仪表盘**: http://localhost:8765
- **WebSocket 端点**: ws://localhost:8765/ws
- **API 端点**: http://localhost:8765/training/metrics

### 实时状态栏
显示当前训练状态：
- 连接状态（绿灯/红灯）
- 当前 Epoch 编号
- 实时训练损失
- 实时验证准确率
- 当前学习率
- 总训练时长
- 训练 run 元数据和运行状态

### 交互功能
- **自动连接**: 打开页面自动连接 WebSocket
- **历史回放**: 刷新页面自动加载历史数据
- **断线重连**: 自动心跳保持连接
- **多客户端**: 支持多个浏览器同时监控

---

## 📂 文件结构

```
face/
├── src/
│   ├── train_tf.py              # TensorFlow 训练脚本（带监控推送）
│   ├── config.py                # 配置文件
│   └── ...
├── monitor_server.py            # FastAPI 监控服务器
├── requirements_tf.txt          # TensorFlow 依赖
├── scripts/
│   ├── run_training_with_monitor.ps1    # Windows 一键启动
│   ├── start_training_monitor.ps1       # Windows 分步启动
│   └── start_training_monitor.sh        # Linux/Mac 启动脚本
└── outputs_tf/                  # 训练输出目录
    ├── best_model.h5            # 最佳模型
    ├── final_model.h5           # 最终模型
    ├── training_log.csv         # CSV 日志
    └── history.csv              # 训练历史
```

---

## 🎯 核心实现原理

### 1. 训练端推送
```python
class RealtimeMonitorCallback(Callback):
    def on_epoch_end(self, epoch, logs=None):
        metrics_data = {
            "epoch": epoch + 1,
            "train_loss": float(logs.get("loss")),
            "val_acc": float(logs.get("val_accuracy")),
            # ...
        }
        requests.post(monitor_url, json=metrics_data)
```

### 2. 服务器广播
```python
@app.post("/training/metrics")
async def receive_metrics(data: dict):
    await manager.broadcast({
        "type": "epoch_metrics",
        "data": data
    })
```

### 3. 前端实时更新
```javascript
ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    if (message.type === 'epoch_metrics') {
        updateCharts(message.data);  // 更新图表
        updateStatusBar(message.data);  // 更新状态栏
    }
};
```

---

## 🔍 监控 API

### 接收训练指标
```bash
POST /training/metrics
Content-Type: application/json

{
  "epoch": 1,
  "train_loss": 0.8234,
  "val_loss": 0.7912,
  "train_acc": 0.6543,
  "val_acc": 0.6821,
  "lr": 0.0003,
  "epoch_time": 45.23,
  "total_time": 45.23
}
```

### 获取训练历史
```bash
GET /history

Response:
{
  "epochs": [...],
  "batches": [...]
}
```

### 重置历史数据
```bash
POST /reset

Response:
{
  "status": "ok",
  "message": "历史已清空"
}
```

### 健康检查
```bash
GET /health

Response:
{
  "status": "healthy",
  "connections": 2,
  "epochs_recorded": 15
}
```

---

## 🎨 可视化效果

监控仪表盘包含：

1. **实时状态栏**
   - 6 个关键指标实时显示
   - 颜色编码状态（绿色=正常，红色=异常）

2. **双曲线图表**
   - 损失曲线：训练损失 vs 验证损失
   - 准确率曲线：训练准确率 vs 验证准确率
   - 平滑曲线、自动缩放

3. **训练历史表格**
   - 完整 epoch 记录
   - 最佳值高亮显示
   - 可滚动查看

4. **响应式设计**
   - 适配桌面和移动端
   - 适合桌面和移动端扫读
   - 工作台风格 UI

---

## ⚡ 性能优化

### 训练端
- 使用 `tf.data.AUTOTUNE` 自动优化管道
- 异步 HTTP 推送，不阻塞训练
- 批次级别推送可选（避免频繁请求）

### 服务器端
- WebSocket 异步广播
- 连接池管理
- 历史数据自动截断（保留最近 1000 条）

### 前端
- Chart.js 高性能渲染
- 增量更新图表（不重新创建）
- WebSocket 心跳保持连接

---

## 🐛 故障排查

### 问题 1: 连接状态显示"已断开"
**解决方案**:
```bash
# 确认监控服务器正在运行
netstat -an | grep 8765

# 重启监控服务器
python monitor_server.py 8765
```

### 问题 2: 训练指标未推送
**解决方案**:
```bash
# 检查训练脚本是否指定了正确的 monitor-url
python -m src.train_tf --monitor-url http://localhost:8765/training/metrics

# 检查防火墙是否阻止了端口 8765
```

### 问题 3: 图表不更新
**解决方案**:
- 按 F12 打开浏览器控制台，查看 WebSocket 错误
- 刷新页面重新连接
- 清除浏览器缓存

---

## 🚧 未来扩展

- [ ] 添加 GPU 利用率监控
- [ ] 支持多任务并行训练监控
- [ ] 集成 TensorBoard 日志
- [ ] 添加邮件/微信通知功能
- [ ] 支持训练过程中动态调整超参数
- [ ] 模型架构可视化

---

## 📄 许可证

MIT License

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

**祝训练顺利！🎉**
