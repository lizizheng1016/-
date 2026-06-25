# Quick Test - Training Monitor Platform (No Interaction)

Write-Host "========================================"
Write-Host "  Training Monitor - Quick Test"
Write-Host "========================================"
Write-Host ""

# Activate virtual environment
if (Test-Path ".venv\Scripts\Activate.ps1") {
    & .venv\Scripts\Activate.ps1
    Write-Host "[OK] Virtual environment activated"
}

# Install dependencies
Write-Host "[1/3] Installing dependencies..."
pip install -q fastapi uvicorn websockets requests 2>$null
Write-Host "[OK] Dependencies ready"

# Start monitor server
Write-Host "[2/3] Starting monitor server..."
$server = Start-Process -FilePath "python" -ArgumentList "monitor_server.py" -WindowStyle Hidden -PassThru
Write-Host "[OK] Server started (PID: $($server.Id))"

Start-Sleep -Seconds 5

# Open browser
Write-Host "[3/3] Opening browser and running simulation..."
Start-Process "http://localhost:8765"

# Run simulation
python test_monitor.py --epochs 15 --delay 1.5 --no-prompt

Write-Host ""
Write-Host "=========================================="
Write-Host "  Test Complete! Check your browser!"
Write-Host "=========================================="
Write-Host ""
Write-Host "Monitor URL: http://localhost:8765"
Write-Host "Server PID: $($server.Id)"
Write-Host ""
Write-Host "To stop server: taskkill /F /PID $($server.Id)"
Write-Host ""
