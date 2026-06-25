"""
Training monitor server for TensorFlow experiments.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn


app = FastAPI(title="训练监控服务器", description="实时训练可视化平台")

# 允许跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ConnectionManager:
    """WebSocket connection and in-memory training state."""

    def __init__(self):
        self.active_connections: list[WebSocket] = []
        self.training_history: list[dict[str, Any]] = []
        self.batch_history: list[dict[str, Any]] = []
        self.current_run: dict[str, Any] = {
            "status": "idle",
            "framework": "TensorFlow",
            "started_at": None,
            "finished_at": None,
        }

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"Client connected. total={len(self.active_connections)}")

        await websocket.send_json({"type": "run_state", "data": self.current_run})
        await websocket.send_json({"type": "history", "data": self.training_history})

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        print(f"Client disconnected. total={len(self.active_connections)}")

    async def broadcast(self, message: dict):
        """Broadcast a JSON message to all connected clients."""
        dead_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                print(f"Send failed: {e}")
                dead_connections.append(connection)

        for conn in dead_connections:
            if conn in self.active_connections:
                self.active_connections.remove(conn)


manager = ConnectionManager()


@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    """返回可视化仪表盘页面"""
    html_path = Path(__file__).parent / "dashboard.html"
    if html_path.exists():
        return FileResponse(html_path)
    return HTMLResponse(content=EMBEDDED_DASHBOARD_HTML)


@app.get("/platform")
async def get_platform():
    """Serve the integrated FER2013 web platform over HTTP."""
    html_path = Path(__file__).parent / "web_interface.html"
    if html_path.exists():
        return FileResponse(html_path)
    raise HTTPException(status_code=404, detail="web_interface.html not found")


@app.get("/docs/{name}")
async def get_project_doc(name: str):
    """Serve local markdown docs without using file:// links."""
    allowed = {
        "QUICKSTART.md",
        "TRAINING_MONITOR_README.md",
        "GRADCAM_GUIDE.md",
        "COMPLETE_SUMMARY.md",
    }
    if name not in allowed:
        raise HTTPException(status_code=404, detail="document not found")
    doc_path = Path(__file__).parent / name
    if not doc_path.exists():
        raise HTTPException(status_code=404, detail="document not found")
    return FileResponse(doc_path, media_type="text/markdown; charset=utf-8")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(websocket)


@app.post("/training/metrics")
async def receive_metrics(data: dict):
    """Receive epoch-level metrics from a training process."""
    epoch = data.get("epoch")
    train_loss = _format_metric(data.get("train_loss"))
    val_acc = _format_metric(data.get("val_acc"))
    print(f"Epoch {epoch} metrics: train_loss={train_loss}, val_acc={val_acc}")

    data.setdefault("timestamp", datetime.now().isoformat())
    if data.get("total_epochs"):
        manager.current_run["total_epochs"] = data["total_epochs"]
    manager.current_run["status"] = "running"
    manager.current_run["last_epoch"] = epoch

    manager.training_history.append(data)

    await manager.broadcast({
        "type": "epoch_metrics",
        "data": data
    })

    return {"status": "ok"}


@app.post("/training/batch")
async def receive_batch_metrics(data: dict):
    """Receive optional batch-level metrics."""
    data.setdefault("timestamp", datetime.now().isoformat())
    manager.batch_history.append(data)

    if len(manager.batch_history) > 1000:
        manager.batch_history = manager.batch_history[-1000:]

    await manager.broadcast({
        "type": "batch_metrics",
        "data": data
    })

    return {"status": "ok"}


@app.get("/history")
async def get_history():
    return {
        "epochs": manager.training_history,
        "batches": manager.batch_history[-100:],
        "run": manager.current_run,
    }


@app.get("/state")
async def get_state():
    return {
        "run": manager.current_run,
        "epochs_recorded": len(manager.training_history),
        "batches_recorded": len(manager.batch_history),
        "connections": len(manager.active_connections),
    }


@app.post("/training/start")
async def training_start(data: dict):
    manager.training_history.clear()
    manager.batch_history.clear()
    manager.current_run = {
        **data,
        "status": "running",
        "framework": data.get("framework", "TensorFlow"),
        "started_at": datetime.now().isoformat(),
        "finished_at": None,
    }
    await manager.broadcast({"type": "reset", "data": {}})
    await manager.broadcast({"type": "run_state", "data": manager.current_run})
    return {"status": "ok", "run": manager.current_run}


@app.post("/training/end")
async def training_end(data: dict):
    manager.current_run.update(data)
    manager.current_run["status"] = data.get("status", "finished")
    manager.current_run["finished_at"] = datetime.now().isoformat()
    await manager.broadcast({"type": "run_state", "data": manager.current_run})
    return {"status": "ok", "run": manager.current_run}


@app.post("/reset")
async def reset_history():
    manager.training_history.clear()
    manager.batch_history.clear()
    manager.current_run = {
        "status": "idle",
        "framework": "TensorFlow",
        "started_at": None,
        "finished_at": None,
    }
    await manager.broadcast({
        "type": "reset",
        "data": {}
    })
    await manager.broadcast({"type": "run_state", "data": manager.current_run})
    return {"status": "ok", "message": "历史已清空"}


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "connections": len(manager.active_connections),
        "epochs_recorded": len(manager.training_history),
        "run_status": manager.current_run.get("status"),
    }


def _format_metric(value: Any) -> str:
    if isinstance(value, (int, float)):
        return f"{value:.4f}"
    return "-"


# 嵌入式仪表盘 HTML（如果没有单独的 dashboard.html 文件）
EMBEDDED_DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>训练监控仪表盘</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        h1 {
            color: white;
            text-align: center;
            margin-bottom: 30px;
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .status-bar {
            background: rgba(255,255,255,0.95);
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.1);
            display: flex;
            justify-content: space-around;
            align-items: center;
            flex-wrap: wrap;
        }
        .status-item {
            text-align: center;
            padding: 10px 20px;
        }
        .status-label {
            font-size: 0.9em;
            color: #666;
            margin-bottom: 5px;
        }
        .status-value {
            font-size: 1.8em;
            font-weight: bold;
            color: #667eea;
        }
        .connection-status {
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            margin-right: 8px;
        }
        .connected {
            background: #10b981;
            box-shadow: 0 0 10px #10b981;
        }
        .disconnected {
            background: #ef4444;
        }
        .charts-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(600px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        .chart-container {
            background: white;
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.1);
        }
        .chart-title {
            font-size: 1.3em;
            font-weight: bold;
            margin-bottom: 15px;
            color: #333;
        }
        canvas {
            max-height: 300px;
        }
        .metrics-table {
            background: white;
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.1);
            overflow-x: auto;
        }
        table {
            width: 100%;
            border-collapse: collapse;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #e5e7eb;
        }
        th {
            background: #f9fafb;
            font-weight: 600;
            color: #374151;
        }
        tr:hover {
            background: #f9fafb;
        }
        .best-value {
            color: #10b981;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 TensorFlow 训练监控仪表盘</h1>

        <div class="status-bar">
            <div class="status-item">
                <div class="status-label">
                    <span class="connection-status" id="connectionDot"></span>
                    连接状态
                </div>
                <div class="status-value" id="connectionStatus">连接中...</div>
            </div>
            <div class="status-item">
                <div class="status-label">当前 Epoch</div>
                <div class="status-value" id="currentEpoch">-</div>
            </div>
            <div class="status-item">
                <div class="status-label">训练损失</div>
                <div class="status-value" id="trainLoss">-</div>
            </div>
            <div class="status-item">
                <div class="status-label">验证准确率</div>
                <div class="status-value" id="valAcc">-</div>
            </div>
            <div class="status-item">
                <div class="status-label">学习率</div>
                <div class="status-value" id="learningRate">-</div>
            </div>
            <div class="status-item">
                <div class="status-label">训练时长</div>
                <div class="status-value" id="trainingTime">-</div>
            </div>
        </div>

        <div class="charts-grid">
            <div class="chart-container">
                <div class="chart-title">📉 损失曲线 (Loss)</div>
                <canvas id="lossChart"></canvas>
            </div>
            <div class="chart-container">
                <div class="chart-title">📈 准确率曲线 (Accuracy)</div>
                <canvas id="accChart"></canvas>
            </div>
        </div>

        <div class="metrics-table">
            <div class="chart-title">📊 训练历史记录</div>
            <table>
                <thead>
                    <tr>
                        <th>Epoch</th>
                        <th>Train Loss</th>
                        <th>Val Loss</th>
                        <th>Train Acc</th>
                        <th>Val Acc</th>
                        <th>Learning Rate</th>
                        <th>Epoch Time</th>
                    </tr>
                </thead>
                <tbody id="historyTable">
                    <tr><td colspan="7" style="text-align: center; color: #999;">等待训练数据...</td></tr>
                </tbody>
            </table>
        </div>
    </div>

    <script>
        // WebSocket 连接
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const ws = new WebSocket(`${protocol}//${window.location.host}/ws`);

        // 数据存储
        const trainingHistory = [];

        // 连接状态
        ws.onopen = () => {
            console.log('✓ WebSocket 连接成功');
            document.getElementById('connectionStatus').textContent = '已连接';
            document.getElementById('connectionDot').className = 'connection-status connected';
        };

        ws.onclose = () => {
            console.log('✗ WebSocket 连接断开');
            document.getElementById('connectionStatus').textContent = '已断开';
            document.getElementById('connectionDot').className = 'connection-status disconnected';
        };

        ws.onerror = (error) => {
            console.error('WebSocket 错误:', error);
        };

        // 接收消息
        ws.onmessage = (event) => {
            const message = JSON.parse(event.data);

            if (message.type === 'epoch_metrics') {
                handleEpochMetrics(message.data);
            } else if (message.type === 'history') {
                handleHistory(message.data);
            } else if (message.type === 'reset') {
                resetDashboard();
            }
        };

        // 处理 Epoch 指标
        function handleEpochMetrics(data) {
            trainingHistory.push(data);
            updateStatusBar(data);
            updateCharts();
            updateTable();
        }

        // 处理历史数据
        function handleHistory(data) {
            trainingHistory.push(...data);
            if (data.length > 0) {
                updateStatusBar(data[data.length - 1]);
                updateCharts();
                updateTable();
            }
        }

        // 更新状态栏
        function updateStatusBar(data) {
            document.getElementById('currentEpoch').textContent = data.epoch || '-';
            document.getElementById('trainLoss').textContent = data.train_loss?.toFixed(4) || '-';
            document.getElementById('valAcc').textContent =
                data.val_acc ? `${(data.val_acc * 100).toFixed(2)}%` : '-';
            document.getElementById('learningRate').textContent =
                data.lr ? data.lr.toExponential(2) : '-';
            document.getElementById('trainingTime').textContent =
                data.total_time ? formatTime(data.total_time) : '-';
        }

        // 格式化时间
        function formatTime(seconds) {
            const h = Math.floor(seconds / 3600);
            const m = Math.floor((seconds % 3600) / 60);
            const s = Math.floor(seconds % 60);
            return h > 0 ? `${h}h ${m}m ${s}s` : `${m}m ${s}s`;
        }

        // 图表配置
        const commonOptions = {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                }
            },
            scales: {
                x: {
                    title: { display: true, text: 'Epoch' }
                }
            }
        };

        // 创建损失图表
        const lossChart = new Chart(document.getElementById('lossChart'), {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'Train Loss',
                        data: [],
                        borderColor: 'rgb(239, 68, 68)',
                        backgroundColor: 'rgba(239, 68, 68, 0.1)',
                        tension: 0.3
                    },
                    {
                        label: 'Val Loss',
                        data: [],
                        borderColor: 'rgb(59, 130, 246)',
                        backgroundColor: 'rgba(59, 130, 246, 0.1)',
                        tension: 0.3
                    }
                ]
            },
            options: {
                ...commonOptions,
                scales: {
                    ...commonOptions.scales,
                    y: { title: { display: true, text: 'Loss' } }
                }
            }
        });

        // 创建准确率图表
        const accChart = new Chart(document.getElementById('accChart'), {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'Train Accuracy',
                        data: [],
                        borderColor: 'rgb(16, 185, 129)',
                        backgroundColor: 'rgba(16, 185, 129, 0.1)',
                        tension: 0.3
                    },
                    {
                        label: 'Val Accuracy',
                        data: [],
                        borderColor: 'rgb(168, 85, 247)',
                        backgroundColor: 'rgba(168, 85, 247, 0.1)',
                        tension: 0.3
                    }
                ]
            },
            options: {
                ...commonOptions,
                scales: {
                    ...commonOptions.scales,
                    y: {
                        title: { display: true, text: 'Accuracy' },
                        min: 0,
                        max: 1
                    }
                }
            }
        });

        // 更新图表
        function updateCharts() {
            const epochs = trainingHistory.map(d => d.epoch);

            // 更新损失图表
            lossChart.data.labels = epochs;
            lossChart.data.datasets[0].data = trainingHistory.map(d => d.train_loss);
            lossChart.data.datasets[1].data = trainingHistory.map(d => d.val_loss);
            lossChart.update();

            // 更新准确率图表
            accChart.data.labels = epochs;
            accChart.data.datasets[0].data = trainingHistory.map(d => d.train_acc);
            accChart.data.datasets[1].data = trainingHistory.map(d => d.val_acc);
            accChart.update();
        }

        // 更新表格
        function updateTable() {
            const tbody = document.getElementById('historyTable');
            tbody.innerHTML = '';

            // 找到最佳值
            const bestValAcc = Math.max(...trainingHistory.map(d => d.val_acc || 0));
            const minValLoss = Math.min(...trainingHistory.map(d => d.val_loss || Infinity));

            trainingHistory.forEach(data => {
                const row = tbody.insertRow();
                row.innerHTML = `
                    <td>${data.epoch}</td>
                    <td>${data.train_loss?.toFixed(4) || '-'}</td>
                    <td class="${data.val_loss === minValLoss ? 'best-value' : ''}">
                        ${data.val_loss?.toFixed(4) || '-'}
                    </td>
                    <td>${data.train_acc ? (data.train_acc * 100).toFixed(2) + '%' : '-'}</td>
                    <td class="${data.val_acc === bestValAcc ? 'best-value' : ''}">
                        ${data.val_acc ? (data.val_acc * 100).toFixed(2) + '%' : '-'}
                    </td>
                    <td>${data.lr ? data.lr.toExponential(2) : '-'}</td>
                    <td>${data.epoch_time ? data.epoch_time.toFixed(1) + 's' : '-'}</td>
                `;
            });
        }

        // 重置仪表盘
        function resetDashboard() {
            trainingHistory.length = 0;
            updateCharts();
            document.getElementById('historyTable').innerHTML =
                '<tr><td colspan="7" style="text-align: center; color: #999;">等待训练数据...</td></tr>';
        }

        // 心跳保持连接
        setInterval(() => {
            if (ws.readyState === WebSocket.OPEN) {
                ws.send('ping');
            }
        }, 30000);
    </script>
</body>
</html>
"""


def start_server(host: str = "0.0.0.0", port: int = 8765):
    """启动监控服务器"""
    print(f"""
{'='*60}
Training monitor server started
{'='*60}
Dashboard: http://localhost:{port}
WebSocket: ws://localhost:{port}/ws
Metrics endpoint: http://localhost:{port}/training/metrics
{'='*60}
Open the dashboard URL in your browser to watch training.
{'='*60}
    """)

    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    import sys

    port = 8765
    if len(sys.argv) > 1:
        port = int(sys.argv[1])

    start_server(port=port)
