$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$dockerDir = "C:\Program Files\Docker\Docker\resources\bin"
if ((Test-Path $dockerDir) -and ($env:Path -notlike "*$dockerDir*")) {
  $env:Path += ";$dockerDir"
}
New-Item -ItemType Directory -Force -Path "backups" | Out-Null
$volume = (docker compose config --volumes | Select-Object -First 1).Trim()
if (-not $volume) {
  Write-Error "Could not resolve compose volume name."
  exit 1
}
docker compose down
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backup = "backups\shlink-db-$timestamp.tgz"
docker run --rm -v "${volume}:/data" -v "${PWD}\backups:/backup" alpine tar czf "/backup/$(Split-Path $backup -Leaf)" -C /data .
Write-Host "Backup created: $backup"
