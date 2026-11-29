param(
  [Parameter(Mandatory = $true)][string]$Backup
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$dockerDir = "C:\Program Files\Docker\Docker\resources\bin"
if ((Test-Path $dockerDir) -and ($env:Path -notlike "*$dockerDir*")) {
  $env:Path += ";$dockerDir"
}
$backupPath = Resolve-Path $Backup
$volume = (docker compose config --volumes | Select-Object -First 1).Trim()
if (-not $volume) {
  Write-Error "Could not resolve compose volume name."
  exit 1
}
docker compose down
docker run --rm -v "${volume}:/data" -v "$(Split-Path $backupPath):/backup" alpine sh -c "rm -rf /data/* && tar xzf /backup/$(Split-Path $backupPath -Leaf) -C /data"
docker compose up -d
Write-Host "Restored $backupPath into volume $volume."
