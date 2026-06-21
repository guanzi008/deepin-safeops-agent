"""Global configuration."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

# Artifact storage
_ARTIFACT_BASE = Path.home() / ".local" / "share" / "deepin-safeops-agent"


def default_artifact_root() -> Path:
    return _ARTIFACT_BASE / "artifacts"


def task_timestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


# Command execution limits
DEFAULT_TIMEOUT_SECONDS = 10
MAX_OUTPUT_CHARS = 4000

# LLM defaults (override via env or CLI args)
ERNIE_API_KEY: str | None = None
ERNIE_SECRET_KEY: str | None = None
ERNIE_MODEL_LITE = "ernie-lite"
ERNIE_MODEL_STRONG = "ernie-3.5"
ERNIE_MODEL = ERNIE_MODEL_STRONG
USE_MOCK_BY_DEFAULT = True

# Privacy guard defaults
SANITIZE_HOME_PATH = True
SANITIZE_EMAIL = True
SANITIZE_PHONE = True
