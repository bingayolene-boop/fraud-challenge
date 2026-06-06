# Verification locale avant soumission hackathon
Set-Location (Join-Path $PSScriptRoot "..")

Write-Host "=== Verification hackathon ===" -ForegroundColor Cyan

$python = $null
foreach ($cmd in @("python", "python3", "py")) {
    if (Get-Command $cmd -ErrorAction SilentlyContinue) {
        $python = $cmd
        break
    }
}

if (-not $python) {
    Write-Host "Python introuvable. Installez-le : https://www.python.org/downloads/" -ForegroundColor Red
    exit 1
}

& $python -m pip install -r requirements.txt -q
if ($LASTEXITCODE -ne 0) { exit 1 }

& $python -m pytest tests/ -v --tb=short
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host ""
Write-Host "OK - tests publics passes. Lancez : streamlit run app.py" -ForegroundColor Green
