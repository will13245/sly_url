$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
New-Item -ItemType Directory -Force -Path "artifacts\tests" | Out-Null

& "$PSScriptRoot\start.ps1"

if (-not (Test-Path ".venv")) {
  python -m venv .venv
}
& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip --disable-pip-version-check | Out-Null
& ".\.venv\Scripts\python.exe" -m pip install -r web\requirements.txt --disable-pip-version-check

& ".\.venv\Scripts\python.exe" -m pytest -q 2>&1 | Tee-Object -FilePath "artifacts\tests\pytest.log"
exit $LASTEXITCODE
