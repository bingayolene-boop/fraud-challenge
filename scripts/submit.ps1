# Soumission hackathon — fork requis avant ce script
Set-Location (Join-Path $PSScriptRoot "..")

$Git = "C:\Program Files\Git\bin\git.exe"
$User = "bingayolene-boop"
$Branch = "hackathon-submission"
$ForkUrl = "https://github.com/$User/fraud-challenge.git"
$PrUrl = "https://github.com/INTELO2026/fraud-challenge/compare/main...${User}:fraud-challenge:${Branch}?expand=1"

Write-Host "=== Soumission hackathon ===" -ForegroundColor Cyan

try {
    $null = Invoke-WebRequest -Uri "https://github.com/$User/fraud-challenge" -Method Head -UseBasicParsing
} catch {
    Write-Host "Fork introuvable. Ouvrez d'abord :" -ForegroundColor Red
    Write-Host "https://github.com/INTELO2026/fraud-challenge/fork" -ForegroundColor Yellow
    Start-Process "https://github.com/INTELO2026/fraud-challenge/fork"
    exit 1
}

& $Git remote set-url origin $ForkUrl
& $Git push -u origin $Branch
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host ""
Write-Host "Push OK. Ouverture de la Pull Request..." -ForegroundColor Green
Start-Process $PrUrl
Write-Host $PrUrl
