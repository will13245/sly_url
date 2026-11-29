$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$dockerDir = "C:\Program Files\Docker\Docker\resources\bin"
if ((Test-Path $dockerDir) -and ($env:Path -notlike "*$dockerDir*")) {
  $env:Path += ";$dockerDir"
}
docker compose down
Write-Host "Stopped compose services. Named volume data is preserved."
