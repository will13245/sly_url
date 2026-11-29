from __future__ import annotations

import pytest

from validators import (
    MAX_VALID_MINUTES,
    ValidationError,
    normalize_short_url,
    validate_custom_slug,
    validate_long_url,
    validate_valid_minutes,
)


def test_http_and_https_are_allowed():
    assert validate_long_url("http://localhost:9001/demo.html") == "http://localhost:9001/demo.html"
    assert validate_long_url("https://example.com/path?a=1") == "https://example.com/path?a=1"


@pytest.mark.parametrize("value", ["", "   ", None])
def test_empty_url_is_rejected(value):
    with pytest.raises(ValidationError) as exc:
        validate_long_url(value)
    assert exc.value.code == "empty_url"


@pytest.mark.parametrize("value", ["ftp://example.com", "javascript:alert(1)", "file:///etc/passwd"])
def test_invalid_protocol_is_rejected(value):
    with pytest.raises(ValidationError) as exc:
        validate_long_url(value)
    assert exc.value.code == "invalid_protocol"


def test_credentials_in_url_are_rejected():
    with pytest.raises(ValidationError) as exc:
        validate_long_url("https://user:password@example.com")
    assert exc.value.code == "credentials_not_allowed"


def test_too_long_url_is_rejected():
    with pytest.raises(ValidationError) as exc:
        validate_long_url("https://example.com/" + ("a" * 3000))
    assert exc.value.code == "url_too_long"


@pytest.mark.parametrize("value", [None, "", "   "])
def test_optional_custom_slug_returns_none(value):
    assert validate_custom_slug(value) is None


@pytest.mark.parametrize("slug", ["api", "REST", "admin", "static", "health"])
def test_reserved_slugs_are_rejected(slug):
    with pytest.raises(ValidationError) as exc:
        validate_custom_slug(slug)
    assert exc.value.code == "reserved_slug"


@pytest.mark.parametrize("slug", ["ab", "a b", "中文", "slug!"])
def test_invalid_slug_format_is_rejected(slug):
    with pytest.raises(ValidationError) as exc:
        validate_custom_slug(slug)
    assert exc.value.code == "invalid_slug"


def test_valid_custom_slug_is_trimmed():
    assert validate_custom_slug(" promo_2026 ") == "promo_2026"


@pytest.mark.parametrize("value", [None, "", "   "])
def test_optional_expiration_returns_none(value):
    assert validate_valid_minutes(value) is None


@pytest.mark.parametrize("value", ["0", "-1", "abc", str(MAX_VALID_MINUTES + 1)])
def test_invalid_expiration_is_rejected(value):
    with pytest.raises(ValidationError) as exc:
        validate_valid_minutes(value)
    assert exc.value.code == "invalid_expiration"


def test_normalize_marks_expired_short_url():
    item = {
        "shortCode": "old",
        "shortUrl": "http://localhost:8080/old",
        "longUrl": "https://example.com",
        "dateCreated": "2026-01-01T00:00:00+00:00",
        "visitsCount": 3,
        "validUntil": "2026-01-02T00:00:00+00:00",
    }
    normalized = normalize_short_url(item)
    assert normalized["is_expired"] is True
    assert normalized["visits"] == 3
