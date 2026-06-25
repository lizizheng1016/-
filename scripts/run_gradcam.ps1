# Grad-CAM 可视化启动脚本 (Windows PowerShell)

$ErrorActionPreference = "Stop"

Write-Host "========================================"
Write-Host "  Grad-CAM 可视化工具"
Write-Host "========================================"
Write-Host ""

# 激活虚拟环境
if (Test-Path ".venv\Scripts\Activate.ps1") {
    & .venv\Scripts\Activate.ps1
    Write-Host "[OK] 虚拟环境已激活"
}

# 检查模型文件
$checkpoint = "outputs\resnet18_*\best_model.pt"
$models = Get-ChildItem -Path $checkpoint -ErrorAction SilentlyContinue | Select-Object -First 1

if (-Not $models) {
    Write-Host "[错误] 未找到训练好的模型" -ForegroundColor Red
    Write-Host "请先训练模型，或指定检查点路径" -ForegroundColor Yellow
    exit 1
}

$modelPath = $models.FullName
Write-Host "[OK] 找到模型: $modelPath" -ForegroundColor Green
Write-Host ""

# 显示菜单
Write-Host "请选择运行模式:" -ForegroundColor Cyan
Write-Host "  1. 单张图片可视化"
Write-Host "  2. 批量处理目录"
Write-Host "  3. 模型对比"
Write-Host "  4. Web 交互界面（推荐）"
Write-Host ""

$choice = Read-Host "输入选项 (1-4)"

switch ($choice) {
    "1" {
        Write-Host ""
        $imagePath = Read-Host "输入图片路径"

        Write-Host "正在生成 Grad-CAM..." -ForegroundColor Yellow
        python -m src.gradcam_enhanced `
            --checkpoint $modelPath `
            --image $imagePath `
            --out outputs/gradcam `
            --colormap jet `
            --alpha 0.5

        Write-Host ""
        Write-Host "[完成] 结果已保存到: outputs/gradcam" -ForegroundColor Green
    }

    "2" {
        Write-Host ""
        $imageDir = Read-Host "输入图片目录"

        Write-Host "正在批量处理..." -ForegroundColor Yellow
        python -m src.gradcam_enhanced `
            --checkpoint $modelPath `
            --image-dir $imageDir `
            --out outputs/gradcam_batch `
            --colormap jet `
            --alpha 0.5

        Write-Host ""
        Write-Host "[完成] 结果已保存到: outputs/gradcam_batch" -ForegroundColor Green
    }

    "3" {
        Write-Host ""
        Write-Host "模型对比需要多个模型检查点" -ForegroundColor Yellow
        Write-Host "示例: python -m src.gradcam_enhanced --compare model1.pt model2.pt --model-names ResNet18 MobileNet --image face.png"
    }

    "4" {
        Write-Host ""
        Write-Host "启动 Web 界面..." -ForegroundColor Yellow
        Write-Host ""
        Write-Host "========================================"
        Write-Host "  Web 界面将在浏览器中打开"
        Write-Host "========================================"
        Write-Host ""

        python -m app.gradcam_web --checkpoint $modelPath --port 7860
    }

    default {
        Write-Host "无效的选项" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "按任意键退出..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
