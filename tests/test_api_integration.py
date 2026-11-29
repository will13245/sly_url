from __future__ import annotations

import re
import time
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from conftest import SHLINK_API_KEY, SHLINK_BASE_URL

pytestmark = pytest.mark.skipif(not SHLINK_API_KEY, reason="SHLINK_API_KEY is not configured")

HEADERS = {"X-Api-Key": SHLINK_API_KEY, "Accept": "application/json", "Content-Type": "application/json"}


def unique_slug(prefix: str) -> str:
    return f"{prefix}-{int(time.time())}"


def request(method: str, path: str, **kwargs):
    return httpx.request(method, f"{SHLINK_BASE_URL}{path}", headers=HEADERS, timeout=15, **kwargs)


def test_shlink_health_is_pass():
    response = httpx.get(f"{SHLINK_BASE_URL}/rest/health", timeout=15)
    assert response.status_code == 200
    assert response.json().get("status") == "pass"


def test_create_and_list_short_url():
    slug = unique_slug("list")
    created = request("POST", "/rest/v3/short-urls", json={"longUrl": "http://localhost:9001/demo.html", "customSlug": slug})
    assert created.status_code in {200, 201}
    listed = request("GET", "/rest/v3/short-urls")
    assert listed.status_code == 200
    codes = {item.get("shortCode") for item in listed.json().get("shortUrls", {}).get("data", [])}
    assert slug in codes


def test_short_url_redirects_to_original():
    slug = unique_slug("redirect")
    request("POST", "/rest/v3/short-urls", json={"longUrl": "http://localhost:9001/demo.html", "customSlug": slug})
    response = httpx.get(f"{SHLINK_BASE_URL}/{slug}", follow_redirects=False, timeout=15)
    assert response.status_code in {301, 302, 307, 308}
    assert response.headers["location"] == "http://localhost:9001/demo.html"


def test_visit_count_matches_real_get_requests():
    slug = unique_slug("visits")
    request("POST", "/rest/v3/short-urls", json={"longUrl": "http://localhost:9001/demo.html", "customSlug": slug})
    for _ in range(3):
        httpx.get(f"{SHLINK_BASE_URL}/{slug}", follow_redirects=False, timeout=15)
    last_count = -1
    for _ in range(15):
        response = request("GET", f"/rest/v3/short-urls/{slug}/visits")
        assert response.status_code == 200
        last_count = response.json().get("visits", {}).get("pagination", {}).get("totalItems", 0)
        if last_count >= 3:
            break
        time.sleep(1)
    assert last_count >= 3


def test_unknown_short_url_api_returns_404():
    response = request("GET", "/rest/v3/short-urls/this-short-code-does-not-exist")
    assert response.status_code == 404


def test_unknown_short_url_visit_returns_404():
    response = httpx.get(f"{SHLINK_BASE_URL}/this-short-code-does-not-exist", follow_redirects=False, timeout=15)
    assert response.status_code == 404


def test_duplicate_custom_slug_returns_problem_details():
    slug = unique_slug("duplicate")
    first = request("POST", "/rest/v3/short-urls", json={"longUrl": "http://localhost:9001/demo.html", "customSlug": slug})
    assert first.status_code in {200, 201}
    second = request("POST", "/rest/v3/short-urls", json={"longUrl": "https://example.com/other", "customSlug": slug})
    assert second.status_code == 400
    assert "non-unique-slug" in second.json().get("type", "")


def test_expired_valid_until_blocks_visits():
    slug = unique_slug("expired")
    past = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat(timespec="seconds")
    created = request("POST", "/rest/v3/short-urls", json={"longUrl": "http://localhost:9001/demo.html", "customSlug": slug, "validUntil": past})
    assert created.status_code in {200, 201}
    response = httpx.get(f"{SHLINK_BASE_URL}/{slug}", follow_redirects=False, timeout=15)
    assert response.status_code == 404


def test_missing_api_key_is_rejected():
    response = httpx.get(f"{SHLINK_BASE_URL}/rest/v3/short-urls", headers={"Accept": "application/json"}, timeout=15)
    assert response.status_code == 401
