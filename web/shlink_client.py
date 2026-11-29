from __future__ import annotations

from typing import Any

import httpx

from config import Settings


class ShlinkError(Exception):
    def __init__(self, status_code: int, error_type: str, title: str, detail: str, payload: dict[str, Any]):
        super().__init__(detail or title)
        self.status_code = status_code
        self.error_type = error_type
        self.title = title
        self.detail = detail
        self.payload = payload


class ShlinkClient:
    def __init__(self, settings: Settings):
        self.settings = settings

    def _request(self, method: str, path: str, *, json: dict | None = None, auth: bool = True) -> dict[str, Any]:
        headers = {"Accept": "application/json"}
        if auth:
            headers["X-Api-Key"] = self.settings.shlink_api_key
        url = f"{self.settings.shlink_base_url}{path}"
        with httpx.Client(timeout=self.settings.request_timeout) as client:
            response = client.request(method, url, headers=headers, json=json)
        if 200 <= response.status_code < 300:
            return response.json() if response.content else {}
        payload: dict[str, Any] = {}
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        raise ShlinkError(
            status_code=response.status_code,
            error_type=str(payload.get("type", "unknown")),
            title=str(payload.get("title", "Shlink API error")),
            detail=str(payload.get("detail", response.text)),
            payload=payload,
        )

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/rest/health", auth=False)

    def create_short_url(self, long_url: str, custom_slug: str | None = None, valid_until: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {"longUrl": long_url}
        if custom_slug:
            body["customSlug"] = custom_slug
        if valid_until:
            body["validUntil"] = valid_until
        return self._request("POST", "/rest/v3/short-urls", json=body)

    def list_short_urls(self) -> list[dict[str, Any]]:
        response = self._request("GET", "/rest/v3/short-urls")
        return response.get("shortUrls", {}).get("data", [])

    def get_visits(self, short_code: str) -> tuple[list[dict[str, Any]], int]:
        response = self._request("GET", f"/rest/v3/short-urls/{short_code}/visits")
        visits = response.get("visits", {})
        data = visits.get("data", [])
        total = visits.get("pagination", {}).get("totalItems", len(data))
        return data, int(total or len(data))
