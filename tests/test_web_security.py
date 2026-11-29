from __future__ import annotations

import pytest

import app as app_module
from shlink_client import ShlinkError


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("SHLINK_API_KEY", "super-secret-host-key-123")
    return app_module.app.test_client()


def test_index_does_not_leak_api_key(client):
    response = client.get("/")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "super-secret-host-key-123" not in html
    assert "X-Api-Key" not in html
    assert "创建短链" in html


def test_create_form_rejects_invalid_protocol(client):
    response = client.post("/create", data={"long_url": "ftp://example.com"}, follow_redirects=True)
    html = response.get_data(as_text=True)
    assert "只允许 http 或 https 协议" in html
    assert "super-secret-host-key-123" not in html


def test_custom_slug_conflict_maps_to_chinese_message(client, monkeypatch):
    def raise_conflict(*args, **kwargs):
        raise ShlinkError(400, "https://shlink.io/api/error/non-unique-slug", "Invalid custom slug", 'Provided slug "taken" is already in use', {})

    monkeypatch.setattr(app_module.client, "create_short_url", raise_conflict)
    response = client.post("/create", data={"long_url": "http://localhost:9001/demo.html", "custom_slug": "taken"}, follow_redirects=True)
    html = response.get_data(as_text=True)
    assert "自定义短码已被占用" in html
    assert "Provided slug" not in html


def test_stats_page_does_not_leak_api_key(client, monkeypatch):
    monkeypatch.setattr(app_module.client, "get_visits", lambda code: ([], 2))
    response = client.get("/stats/demo")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "统计访问数：2" in html
    assert "super-secret-host-key-123" not in html


def test_health_endpoint_returns_pass(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "pass"}


def test_degraded_list_shows_error_without_stack(client, monkeypatch):
    def raise_api_error(*args, **kwargs):
        raise ShlinkError(500, "https://shlink.io/api/error/internal-server-error", "Internal", "boom", {})

    monkeypatch.setattr(app_module.client, "list_short_urls", raise_api_error)
    response = client.get("/")
    html = response.get_data(as_text=True)
    assert "Shlink API 返回异常" in html
    assert "Traceback" not in html
