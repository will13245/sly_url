from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def load_local_env() -> None:
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


@dataclass(frozen=True)
class Settings:
    shlink_base_url: str
    shlink_api_key: str
    web_port: int
    request_timeout: float
    web_secret_key: str

    @classmethod
    def from_env(cls) -> "Settings":
        load_local_env()
        return cls(
            shlink_base_url=os.getenv("SHLINK_BASE_URL", "http://shlink:8080").rstrip("/"),
            shlink_api_key=os.getenv("SHLINK_API_KEY", os.getenv("INITIAL_API_KEY", "")),
            web_port=int(os.getenv("WEB_PORT", "8501")),
            request_timeout=float(os.getenv("SHLINK_TIMEOUT", "8")),
            web_secret_key=os.getenv("WEB_SECRET_KEY", "local-development-secret-change-me"),
        )
