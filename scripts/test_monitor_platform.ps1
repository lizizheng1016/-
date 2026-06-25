# 快速测试监控平台 (Windows PowerShell)

$ErrorActionPreference = "Continue"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  快速测试训练监控平台" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查虚拟环境
if (-Not (Test-Path ".venv\Scripts\Activate.ps1")) {
    Write-Host "[步骤 1/4] 创建虚拟环境..." -ForegroundColor Yellow
    python -m venv .venv
} else {
    Write-Host "[步骤 1/4] 虚拟环境已存在" -ForegroundColor Green
}

# 激活虚拟环境
& .venv\Scripts\Activate.ps1
Write-Host "[OK] 虚拟环境已激活" -ForegroundColor Green

# 安装最小依赖
Write-Host "[步骤 2/4] 安装依赖..." -ForegroundColor Yellow
pip install -q fastapi uvicorn websockets requests 2>$null
Write-Host "[OK] 依赖安装完成" -ForegroundColor Green

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  启动测试流程" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 启动监控服务器（后台进程）
Write-Host "[步骤 3/4] 启动监控服务器..." -ForegroundColor Yellow
$serverProcess = Start-Process -FilePath "python" `
    -ArgumentList "monitor_server.py" `
    -WorkingDirectory $PWD `
    -WindowStyle Hidden `
    -PassThru

Write-Host "[OK] 监控服务器已启动 (PID: $($serverProcess.Id))" -ForegroundColor Green

# 等待服务器启动
Write-Host "等待服务器启动..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# 打开浏览器
Write-Host "[步骤 4/4] 打开监控仪表盘..." -ForegroundColor Yellow
Start-Process "http://localhost:8765"
Write-Host "[OK] 浏览器已打开" -ForegroundColor Green

Start-Sleep -Seconds 2

# 运行模拟训练
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  开始模拟训练" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

python test_monitor.py --epochs 15 --delay 1.5 --no-prompt

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  测试完成！" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "提示:" -ForegroundColor Cyan
Write-Host "  - 监控页面仍在运行，可以继续查看" -ForegroundColor White
Write-Host "  - 再次运行模拟训练: python test_monitor.py --no-prompt" -ForegroundColor White
Write-Host "  - 访问监控页面: http://localhost:8765" -ForegroundColor White
Write-Host ""
Write-Host "按任意键停止监控服务器..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

# 停止监控服务器
Write-Host ""
Write-Host "正在停止监控服务器..." -ForegroundColor Yellow
if ($serverProcess -and !$serverProcess.HasExited) {
    Stop-Process -Id $serverProcess.Id -Force -ErrorAction SilentlyContinue
    Write-Host "[OK] 监控服务器已停止" -ForegroundColor Green
} else {
    Write-Host "[WARN] 服务器进程未找到或已停止" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "测试完成！感谢使用。" -ForegroundColor Cyan
