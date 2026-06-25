# 一键启动训练 + 监控平台 (Windows PowerShell)

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  启动完整训练监控系统" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 激活虚拟环境
if (Test-Path ".venv\Scripts\Activate.ps1") {
    & .venv\Scripts\Activate.ps1
    Write-Host "[✓] 虚拟环境已激活" -ForegroundColor Green
} else {
    Write-Host "[!] 正在创建虚拟环境..." -ForegroundColor Yellow
    python -m venv .venv
    & .venv\Scripts\Activate.ps1
}

# 安装依赖
Write-Host "[✓] 安装依赖..." -ForegroundColor Yellow
pip install -q -r requirements_tf.txt

# 启动监控服务器
Write-Host "[✓] 启动监控服务器 (端口 8765)..." -ForegroundColor Yellow
$serverJob = Start-Job -ScriptBlock {
    param($workDir)
    Set-Location $workDir
    & .venv\Scripts\python.exe monitor_server.py 8765
} -ArgumentList $PWD

Start-Sleep -Seconds 3

# 打开浏览器
Start-Process "http://localhost:8765"
Write-Host "[✓] 浏览器已打开监控页面" -ForegroundColor Green

# 等待用户查看
Start-Sleep -Seconds 2

# 启动训练
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  开始训练模型" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

python -m src.train_tf `
    --csv data/fer2013.csv `
    --output outputs_tf `
    --epochs 20 `
    --batch-size 128 `
    --lr 0.0003 `
    --image-size 224 `
    --augment `
    --balanced-loss `
    --monitor-url "http://localhost:8765/training/metrics"

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  训练完成！" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "按任意键停止监控服务器..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

# 停止监控服务器
Stop-Job -Job $serverJob
Remove-Job -Job $serverJob

Write-Host "[✓] 监控服务器已停止" -ForegroundColor Green
