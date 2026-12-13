# Digi School Agent - Backend Startup Script
Write-Host "Starting Digi School Agent Backend..." -ForegroundColor Green
Write-Host ""

# Function to test Python command
function Test-PythonCommand {
    param($command)
    try {
        $version = & $command --version 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Found Python: $version" -ForegroundColor Green
            return $true
        }
    } catch {
        return $false
    }
    return $false
}

# Try different Python commands
$pythonCommands = @("python", "python3", "py")
$pythonFound = $false

foreach ($cmd in $pythonCommands) {
    if (Test-PythonCommand $cmd) {
        Write-Host "Using command: $cmd" -ForegroundColor Cyan
        Set-Location -Path "backend"
        & $cmd main.py
        $pythonFound = $true
        break
    }
}

if (-not $pythonFound) {
    Write-Host "ERROR: Python not found!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Solutions:" -ForegroundColor Yellow
    Write-Host "1. Install Python from: https://www.python.org/downloads/" -ForegroundColor White
    Write-Host "2. OR install from Microsoft Store" -ForegroundColor White
    Write-Host "3. After installation, add Python to PATH" -ForegroundColor White
    Write-Host ""
    Write-Host "To add Python to PATH:" -ForegroundColor Yellow
    Write-Host "  - Search 'Environment Variables' in Windows" -ForegroundColor White
    Write-Host "  - Edit 'Path' variable" -ForegroundColor White
    Write-Host "  - Add Python installation directory" -ForegroundColor White
    Write-Host ""
    Read-Host "Press Enter to exit"
}
