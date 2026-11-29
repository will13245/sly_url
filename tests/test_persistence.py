from __future__ import annotations

import subprocess
import time
from pathlib import Path

import httpx
import pytest

from conftest import REPO_ROOT, SHLINK_API_KEY, SHLINK_BASE_URL

DOCKER = r"C:\Program Files\Docker\Docker\resources\bin\docker.exe"

pytestmark = pytest.mark.skipif(not Path(DOCKER).exists() or not SHLINK_API_KEY, reason="docker or api key is not configured")


def compose(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([DOCKER, "compose", *args], cwd=REPO_ROOT, capture_output=True, text=True)


def unique_slug(prefix: str) -> str:
    return f"{prefix}-{int(time.time())}"


def api_headers():
    return {"X-Api-Key": SHLINK_API_KEY, "Accept": "application/json", "Content-Type": "application/json"}


def wait_for_short_url(slug: str) -> None:
    deadline = time.time() + 60
    while time.time() < deadline:
        response = httpx.get(f"{SHLINK_BASE_URL}/rest/v3/short-urls/{slug}", headers=api_headers(), timeout=15)
        if response.status_code == 200:
            return
        time.sleep(3)
    raise AssertionError(f"short url {slug} was not found after restart")


def test_container_rebuild_preserves_short_url():
    slug = unique_slug("persist")
    created = httpx.post(
        f"{SHLINK_BASE_URL}/rest/v3/short-urls",
        headers=api_headers(),
        json={"longUrl": "http://localhost:9001/demo.html", "customSlug": slug},
        timeout=15,
    )
    assert created.status_code in {200, 201}
    assert compose("down").returncode == 0
    assert compose("up", "-d").returncode == 0
    time.sleep(10)
    wait_for_short_url(slug)


def test_backup_script_creates_archive():
    backup_dir = REPO_ROOT / "backups"
    backup_dir.mkdir(exist_ok=True)
    before = set(backup_dir.glob("*.tgz"))
    result = subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(REPO_ROOT / "scripts" / "backup.ps1")], cwd=REPO_ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    after = set(backup_dir.glob("*.tgz"))
    assert after - before


def test_restore_script_runs_without_error():
    backups = sorted((REPO_ROOT / "backups").glob("*.tgz"))
    assert backups, "backup archive must exist before restore test"
    result = subprocess.run(
        ["powershell", "-ExecutionPolicy", "Bypass", "-File", str(REPO_ROOT / "scripts" / "restore.ps1"), "-Backup", str(backups[-1])],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
