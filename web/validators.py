from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

MAX_URL_LENGTH = 2048
MAX_VALID_MINUTES = 365 * 24 * 60
RESERVED_SLUGS = {"api", "rest", "health", "admin", "static", "expired", "create", "list", "stats"}
SLUG_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,30}$")


class ValidationError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def validate_long_url(value: str | None) -> str:
    if value is None:
        raise ValidationError("empty_url", "长链接不能为空。")
    long_url = value.strip()
    if not long_url:
        raise ValidationError("empty_url", "长链接不能为空。")
    if len(long_url) > MAX_URL_LENGTH:
        raise ValidationError("url_too_long", f"长链接不能超过 {MAX_URL_LENGTH} 个字符。")
    parsed = urlparse(long_url)
    if parsed.scheme not in {"http", "https"}:
        raise ValidationError("invalid_protocol", "只允许 http 或 https 协议。")
    if not parsed.netloc:
        raise ValidationError("invalid_url", "请输入合法的 http/https 地址。")
    if parsed.username or parsed.password:
        raise ValidationError("credentials_not_allowed", "长链接不能包含用户名或密码。")
    if "@" in parsed.netloc:
        raise ValidationError("credentials_not_allowed", "长链接不能包含用户名或密码。")
    return long_url


def validate_custom_slug(value: str | None) -> str | None:
    if value is None:
        return None
    slug = value.strip()
    if not slug:
        return None
    if slug.lower() in RESERVED_SLUGS:
        raise ValidationError("reserved_slug", "该短码是系统保留路径，请更换。")
    if not SLUG_PATTERN.fullmatch(slug):
        raise ValidationError("invalid_slug", "自定义短码只能使用字母、数字、下划线和短横线，长度 3-30。")
    return slug


def validate_valid_minutes(raw_value: str | None) -> str | None:
    if raw_value is None:
        return None
    text = str(raw_value).strip()
    if not text:
        return None
    try:
        minutes = int(text)
    except ValueError as exc:
        raise ValidationError("invalid_expiration", "有效期必须是正整数分钟。") from exc
    if minutes <= 0:
        raise ValidationError("invalid_expiration", "有效期必须大于 0 分钟。")
    if minutes > MAX_VALID_MINUTES:
        raise ValidationError("invalid_expiration", f"有效期最长不能超过 {MAX_VALID_MINUTES} 分钟。")
    valid_until = now_utc() + timedelta(minutes=minutes)
    return valid_until.isoformat(timespec="seconds")


def normalize_short_url(item: dict) -> dict:
    valid_until = item.get("validUntil")
    parsed_until = parse_iso_datetime(valid_until)
    visits = item.get("visitsCount")
    if visits is None:
        visits = item.get("visits")
    if visits is None:
        visits = 0
    return {
        "short_code": item.get("shortCode"),
        "short_url": item.get("shortUrl"),
        "long_url": item.get("longUrl"),
        "created_at": item.get("dateCreated"),
        "visits": visits,
        "valid_until": valid_until,
        "is_expired": bool(parsed_until and parsed_until < now_utc()),
    }
