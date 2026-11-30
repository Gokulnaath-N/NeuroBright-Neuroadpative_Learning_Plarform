# NeuroBright — Day 0 Environment Check (Read-Only)
Write-Host "=== NeuroBright Environment Check ===" -ForegroundColor Cyan

# 1. Git
if (Get-Command git -ErrorAction SilentlyContinue) {
    $branch = git rev-parse --abbrev-ref HEAD
    Write-Host "[OK] Git installed | Current branch: $branch" -ForegroundColor Green
} else {
    Write-Host "[FAIL] Git not found in PATH" -ForegroundColor Red
}

# 2. Node.js & npm
if (Get-Command node -ErrorAction SilentlyContinue) {
    $nodeVer = node -v
    $npmVer = npm -v
    Write-Host "[OK] Node.js $nodeVer | npm $npmVer" -ForegroundColor Green
} else {
    Write-Host "[FAIL] Node.js not found in PATH" -ForegroundColor Red
}

# 3. Python (neurobright_env)
$pyPath = Join-Path $PSScriptRoot "..\neurobright_env\Scripts\python.exe"
if (Test-Path $pyPath) {
    $pyVer = & $pyPath --version
    Write-Host "[OK] Python venv found: $pyVer" -ForegroundColor Green
} else {
    Write-Host "[WARN] neurobright_env\Scripts\python.exe not found" -ForegroundColor Yellow
}

# 4. GPU (nvidia-smi)
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    $gpu = nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv,noheader
    Write-Host "[OK] GPU: $gpu" -ForegroundColor Green
} else {
    Write-Host "[WARN] nvidia-smi not found (CPU-only mode)" -ForegroundColor Yellow
}

# 5. Docker (optional in Day 0)
if (Get-Command docker -ErrorAction SilentlyContinue) {
    $dockerVer = docker --version
    Write-Host "[OK] Docker: $dockerVer" -ForegroundColor Green
} else {
    Write-Host "[INFO] Docker not installed (use local process workflow)" -ForegroundColor Yellow
}

# 6. Env files check
$envTemplates = @(".env.example", "frontend\.env.example", "frontend\Backend\.env.example", "ml_service\.env.example")
foreach ($tmpl in $envTemplates) {
    $full = Join-Path (Join-Path $PSScriptRoot "..") $tmpl
    if (Test-Path $full) {
        Write-Host "[OK] Template exists: $tmpl" -ForegroundColor Green
    } else {
        Write-Host "[FAIL] Missing template: $tmpl" -ForegroundColor Red
    }
}
