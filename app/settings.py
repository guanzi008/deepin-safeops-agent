"""Persistent application settings."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict

from app import config
from app.models.base_llm import BaseLLM
from app.models.baidu_router import BaiduModelRouter
from app.models.baidu_router import MODEL_LITE, MODEL_STRONG
from app.models.ernie_client import ErnieClient
from app.models.mock_llm import MockLLM

APP_ID = "deepin-safeops-agent"
DEFAULT_BAIDU_ENDPOINT = "https://qianfan.baidubce.com/v2/chat/completions"


def default_config_dir() -> Path:
    xdg_config_home = os.environ.get("XDG_CONFIG_HOME")
    if xdg_config_home:
        return Path(xdg_config_home) / APP_ID
    return Path.home() / ".config" / APP_ID


def default_settings_path() -> Path:
    return default_config_dir() / "settings.json"


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass
class AppSettings:
    model_provider: str = "mock"
    use_mock_by_default: bool = config.USE_MOCK_BY_DEFAULT
    baidu_auth_mode: str = "aistudio_token"
    baidu_api_key: str = ""
    baidu_secret_key: str = ""
    baidu_lite_access_token: str = ""
    baidu_strong_access_token: str = ""
    baidu_lite_model: str = MODEL_LITE
    baidu_strong_model: str = MODEL_STRONG
    request_timeout_seconds: int = 30

    def __post_init__(self) -> None:
        self.model_provider = (self.model_provider or "mock").strip().lower()
        self.baidu_auth_mode = (self.baidu_auth_mode or "aistudio_token").strip().lower()
        self.baidu_lite_model = (self.baidu_lite_model or MODEL_LITE).strip()
        self.baidu_strong_model = (self.baidu_strong_model or MODEL_STRONG).strip()
        self.request_timeout_seconds = max(5, int(self.request_timeout_seconds or 30))

    @classmethod
    def from_env(cls) -> "AppSettings":
        return cls(
            model_provider=os.environ.get("DEEPIN_SAFEOPS_MODEL_PROVIDER", "mock"),
            use_mock_by_default=_env_bool("DEEPIN_SAFEOPS_USE_MOCK", config.USE_MOCK_BY_DEFAULT),
            baidu_auth_mode=os.environ.get("ERNIE_AUTH_MODE", "aistudio_token"),
            baidu_api_key=os.environ.get("ERNIE_API_KEY", ""),
            baidu_secret_key=os.environ.get("ERNIE_SECRET_KEY", ""),
            baidu_lite_access_token=os.environ.get("ERNIEBOT_ACCESS_TOKEN", ""),
            baidu_strong_access_token=os.environ.get("ERNIEBOT_STRONG_TOKEN", ""),
            baidu_lite_model=os.environ.get("MODEL_LITE", MODEL_LITE),
            baidu_strong_model=os.environ.get("MODEL_STRONG", MODEL_STRONG),
            request_timeout_seconds=int(os.environ.get("ERNIE_TIMEOUT_SECONDS", "30")),
        )

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "AppSettings":
        base = asdict(cls.from_env())
        for key in base:
            if key in payload:
                base[key] = payload[key]
        base["request_timeout_seconds"] = int(base.get("request_timeout_seconds") or 30)
        raw_mock = base.get("use_mock_by_default")
        if isinstance(raw_mock, str):
            base["use_mock_by_default"] = raw_mock.strip().lower() in {"1", "true", "yes", "y", "on"}
        else:
            base["use_mock_by_default"] = bool(raw_mock)
        return cls(**base)

    def to_dict(self, *, mask_secrets: bool = False) -> Dict[str, Any]:
        payload = asdict(self)
        if mask_secrets:
            for key in (
                "baidu_api_key",
                "baidu_secret_key",
                "baidu_lite_access_token",
                "baidu_strong_access_token",
            ):
                if payload.get(key):
                    payload[key] = "******"
        return payload


def load_settings(path: Path | None = None) -> AppSettings:
    settings_path = path or default_settings_path()
    if not settings_path.exists():
        return AppSettings.from_env()
    try:
        payload = json.loads(settings_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return AppSettings.from_env()
    if not isinstance(payload, dict):
        return AppSettings.from_env()
    return AppSettings.from_dict(payload)


def save_settings(settings: AppSettings, path: Path | None = None) -> Path:
    settings_path = path or default_settings_path()
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    settings_path.write_text(
        json.dumps(settings.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    settings_path.chmod(0o600)
    return settings_path


def build_llm(settings: AppSettings | None = None) -> BaseLLM:
    effective = settings or load_settings()
    if effective.model_provider.lower() in {"baidu", "ernie", "wenxin"}:
        lite_token = effective.baidu_lite_access_token
        strong_token = effective.baidu_strong_access_token or lite_token
        lite_client = ErnieClient(
            api_key=effective.baidu_api_key if effective.baidu_auth_mode == "qianfan_api_key" else "",
            secret_key=effective.baidu_secret_key if effective.baidu_auth_mode == "qianfan_api_key" else "",
            access_token=lite_token,
            model=effective.baidu_lite_model,
            endpoint=DEFAULT_BAIDU_ENDPOINT,
            timeout_seconds=effective.request_timeout_seconds,
        )
        strong_client = ErnieClient(
            api_key=effective.baidu_api_key if effective.baidu_auth_mode == "qianfan_api_key" else "",
            secret_key=effective.baidu_secret_key if effective.baidu_auth_mode == "qianfan_api_key" else "",
            access_token=strong_token,
            model=effective.baidu_strong_model,
            endpoint=DEFAULT_BAIDU_ENDPOINT,
            timeout_seconds=effective.request_timeout_seconds,
        )
        return BaiduModelRouter(
            lite_client=lite_client,
            strong_client=strong_client,
            lite_model=effective.baidu_lite_model,
            strong_model=effective.baidu_strong_model,
        )
    return MockLLM()
