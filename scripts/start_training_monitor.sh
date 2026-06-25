#!/bin/bash
# 启动训练监控平台脚本 (Linux/Mac)

echo "========================================"
echo "  TensorFlow 训练可视化监控平台启动"
echo "========================================"
echo ""

# 激活虚拟环境
if [ ! -d ".venv" ]; then
    echo "[步骤 1/4] 创建虚拟环境..."
    python3 -m venv .venv
fi

source .venv/bin/activate
echo "[✓] 虚拟环境已激活"

# 安装依赖
echo "[步骤 2/4] 安装依赖..."
pip install -q -r requirements_tf.txt

# 启动监控服务器
echo "[步骤 3/4] 启动监控服务器..."
python monitor_server.py 8765 &
SERVER_PID=$!

sleep 3

# 打开浏览器
echo "[步骤 4/4] 打开监控页面..."
if [[ "$OSTYPE" == "darwin"* ]]; then
    open "http://localhost:8765"
else
    xdg-open "http://localhost:8765" 2>/dev/null || echo "请手动打开: http://localhost:8765"
fi

echo ""
echo "========================================"
echo "  监控平台启动完成！"
echo "========================================"
echo ""
echo "📍 监控地址: http://localhost:8765"
echo "📊 实时查看训练进度"
echo ""
echo "接下来请运行训练脚本:"
echo "  python -m src.train_tf --csv data/fer2013.csv --epochs 20 --batch-size 128 --augment --balanced-loss"
echo ""
echo "按 Ctrl+C 停止监控服务器"
echo ""

# 等待用户中断
trap "kill $SERVER_PID 2>/dev/null; echo '监控服务器已停止'; exit" INT TERM
wait $SERVER_PID
