$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$dockerDir = "C:\Program Files\Docker\Docker\resources\bin"
if ((Test-Path $dockerDir) -and ($env:Path -notlike "*$dockerDir*")) {
  $env:Path += ";$dockerDir"
}

function New-RandomSecret([int]$Length = 40) {
  $chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
  return -join ((1..$Length) | ForEach-Object { $chars[(Get-Random -Maximum $chars.Length)] })
}

if (-not (Test-Path ".env")) {
  $content = Get-Content ".env.example" -Raw
  $content = $content -replace "replace-with-a-long-random-password", (New-RandomSecret 48)
  $content = $content -replace "replace-with-a-long-random-api-key", (New-RandomSecret 48)
  Set-Content -Path ".env" -Value $content -Encoding utf8
  Write-Host "Created local .env from template without printing secrets."
}

docker compose config --quiet | Out-Null
docker compose up -d --build

$deadline = (Get-Date).AddMinutes(5)
while ((Get-Date) -lt $deadline) {
  $shlinkReady = $false
  $webReady = $false
  $demoReady = $false
  try { $shlinkReady = (Invoke-WebRequest -UseBasicParsing -Uri "http://localhost:8080/rest/health" -TimeoutSec 3).StatusCode -eq 200 } catch {}
  try { $webReady = (Invoke-WebRequest -UseBasicParsing -Uri "http://localhost:8501/health" -TimeoutSec 3).StatusCode -eq 200 } catch {}
  try { $demoReady = (Invoke-WebRequest -UseBasicParsing -Uri "http://localhost:9001/demo.html" -TimeoutSec 3).StatusCode -eq 200 } catch {}
  if ($shlinkReady -and $webReady -and $demoReady) {
    Write-Host "All services are healthy: Shlink :8080, Web :8501, Demo :9001."
    exit 0
  }
  Start-Sleep -Seconds 3
}
Write-Error "Services did not become healthy before the deadline."
exit 1
