from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path

import httpx
import pytest

from conftest import REPO_ROOT

DOCKER = shutil.which("docker") or r"C:\Program Files\Docker\Docker\resources\bin\docker.exe"

pytestmark = pytest.mark.skipif(not Path(DOCKER).exists(), reason="docker is not installed")


def compose(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([DOCKER, "compose", *args], cwd=REPO_ROOT, capture_output=True, text=True)


def test_compose_config_is_valid():
    result = compose("config", "--quiet")
    assert result.returncode == 0, result.stderr


def test_web_image_builds():
    result = compose("build", "web")
    assert result.returncode == 0, result.stderr


def test_core_services_become_healthy():
    assert compose("up", "-d").returncode == 0
    deadline = time.time() + 180
    last_output = ""
    while time.time() < deadline:
        result = compose("ps")
        last_output = result.stdout + result.stderr
        if all(name in last_output for name in ["sly-db", "sly-shlink", "sly-web"]) and "healthy" in last_output:
            break
        time.sleep(5)
    assert "sly-db" in last_output
    assert "sly-shlink" in last_output
    assert "sly-web" in last_output
    assert "healthy" in last_output


def test_web_container_can_resolve_shlink_service_name():
    code = "import urllib.request; urllib.request.urlopen('http://shlink:8080/rest/health')"
    result = subprocess.run([DOCKER, "compose", "exec", "-T", "web", "python", "-c", code], cwd=REPO_ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_demo_long_url_target_is_reachable():
    response = httpx.get("http://localhost:9001/demo.html", timeout=15)
    assert response.status_code == 200
    assert "短链跳转目标演示页" in response.text
