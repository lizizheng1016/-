# Quick Test - Training Monitor Platform

$ErrorActionPreference = "Continue"

Write-Host "========================================"
Write-Host "  Quick Test - Training Monitor"
Write-Host "========================================"
Write-Host ""

# Check virtual environment
if (-Not (Test-Path ".venv\Scripts\Activate.ps1")) {
    Write-Host "[Step 1/4] Creating virtual environment..."
    python -m venv .venv
} else {
    Write-Host "[Step 1/4] Virtual environment exists"
}

# Activate virtual environment
& .venv\Scripts\Activate.ps1
Write-Host "[OK] Virtual environment activated"

# Install dependencies
Write-Host "[Step 2/4] Installing dependencies..."
pip install -q fastapi uvicorn websockets requests 2>$null
Write-Host "[OK] Dependencies installed"

Write-Host ""
Write-Host "========================================"
Write-Host "  Starting Test"
Write-Host "========================================"
Write-Host ""

# Start monitor server (background)
Write-Host "[Step 3/4] Starting monitor server..."
$serverProcess = Start-Process -FilePath "python" `
    -ArgumentList "monitor_server.py" `
    -WorkingDirectory $PWD `
    -WindowStyle Hidden `
    -PassThru

Write-Host "[OK] Monitor server started (PID: $($serverProcess.Id))"

# Wait for server to start
Write-Host "Waiting for server..."
Start-Sleep -Seconds 5

# Open browser
Write-Host "[Step 4/4] Opening dashboard..."
Start-Process "http://localhost:8765"
Write-Host "[OK] Browser opened"

Start-Sleep -Seconds 2

# Run simulation
Write-Host ""
Write-Host "========================================"
Write-Host "  Starting Simulation"
Write-Host "========================================"
Write-Host ""

python test_monitor.py --epochs 15 --delay 1.5 --no-prompt

Write-Host ""
Write-Host "========================================"
Write-Host "  Test Complete!"
Write-Host "========================================"
Write-Host ""
Write-Host "Tips:"
Write-Host "  - Monitor page is still running"
Write-Host "  - Run again: python test_monitor.py --no-prompt"
Write-Host "  - Visit: http://localhost:8765"
Write-Host ""
Write-Host "Press any key to stop server..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

# Stop server
Write-Host ""
Write-Host "Stopping server..."
if ($serverProcess -and !$serverProcess.HasExited) {
    Stop-Process -Id $serverProcess.Id -Force -ErrorAction SilentlyContinue
    Write-Host "[OK] Server stopped"
}

Write-Host ""
Write-Host "Done!"
