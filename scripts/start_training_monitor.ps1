# 启动训练监控平台脚本 (Windows PowerShell)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  TensorFlow 训练可视化监控平台启动" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查虚拟环境
if (-Not (Test-Path ".venv\Scripts\Activate.ps1")) {
    Write-Host "[错误] 未找到虚拟环境，正在创建..." -ForegroundColor Red
    python -m venv .venv
    Write-Host "[完成] 虚拟环境创建成功" -ForegroundColor Green
}

# 激活虚拟环境
Write-Host "[步骤 1/4] 激活虚拟环境..." -ForegroundColor Yellow
& .venv\Scripts\Activate.ps1

# 安装依赖
Write-Host "[步骤 2/4] 安装 TensorFlow 和相关依赖..." -ForegroundColor Yellow
pip install -q -r requirements_tf.txt

# 启动监控服务器（后台运行）
Write-Host "[步骤 3/4] 启动监控服务器..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD'; .venv\Scripts\Activate.ps1; python monitor_server.py 8765" -WindowStyle Normal

# 等待服务器启动
Start-Sleep -Seconds 3

# 打开浏览器
Write-Host "[步骤 4/4] 打开监控仪表盘..." -ForegroundColor Yellow
Start-Process "http://localhost:8765"

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  监控平台启动完成！" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "📍 监控地址: http://localhost:8765" -ForegroundColor Cyan
Write-Host "📊 实时查看训练进度" -ForegroundColor Cyan
Write-Host ""
Write-Host "接下来请运行训练脚本:" -ForegroundColor Yellow
Write-Host "  python -m src.train_tf --csv data/fer2013.csv --epochs 20 --batch-size 128 --augment --balanced-loss" -ForegroundColor White
Write-Host ""
