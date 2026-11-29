from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = ROOT / "web"
sys.path.insert(0, str(WEB_DIR))

from config import load_local_env  # noqa: E402

load_local_env()
os.environ.setdefault("SHLINK_BASE_URL", "http://localhost:8080")
os.environ.setdefault("SHLINK_API_KEY", os.getenv("INITIAL_API_KEY", ""))
os.environ.setdefault("WEB_SECRET_KEY", "pytest-secret")

REPO_ROOT = ROOT
SHLINK_BASE_URL = os.environ["SHLINK_BASE_URL"]
SHLINK_API_KEY = os.environ["SHLINK_API_KEY"]
WEB_URL = "http://localhost:8501"
