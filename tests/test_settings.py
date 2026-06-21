from pathlib import Path

from app.models.baidu_router import BaiduModelRouter
from app.models.mock_llm import MockLLM
from app.settings import AppSettings, build_llm, load_settings, save_settings


def test_settings_round_trip(tmp_path):
    path = tmp_path / "settings.json"
    settings = AppSettings(
        model_provider="baidu",
        use_mock_by_default=False,
        baidu_auth_mode="aistudio_token",
        baidu_lite_access_token="lite-token",
        baidu_strong_access_token="strong-token",
        baidu_lite_model="ernie-lite",
        baidu_strong_model="ernie-3.5",
    )

    save_settings(settings, path)
    loaded = load_settings(path)

    assert loaded.model_provider == "baidu"
    assert loaded.use_mock_by_default is False
    assert loaded.baidu_lite_access_token == "lite-token"
    assert loaded.baidu_strong_model == "ernie-3.5"
    assert oct(path.stat().st_mode & 0o777) == "0o600"


def test_load_settings_from_env(monkeypatch):
    monkeypatch.setenv("DEEPIN_SAFEOPS_MODEL_PROVIDER", "baidu")
    monkeypatch.setenv("DEEPIN_SAFEOPS_USE_MOCK", "false")
    monkeypatch.setenv("ERNIEBOT_ACCESS_TOKEN", "lite")
    monkeypatch.setenv("ERNIEBOT_STRONG_TOKEN", "strong")
    monkeypatch.setenv("MODEL_LITE", "ernie-lite")
    monkeypatch.setenv("MODEL_STRONG", "ernie-3.5")

    settings = load_settings(Path("/missing/settings.json"))

    assert settings.model_provider == "baidu"
    assert settings.use_mock_by_default is False
    assert settings.baidu_lite_access_token == "lite"
    assert settings.baidu_strong_access_token == "strong"


def test_build_llm_uses_mock_by_default():
    llm = build_llm(AppSettings(model_provider="mock"))
    assert isinstance(llm, MockLLM)


def test_build_llm_uses_baidu_router():
    llm = build_llm(
        AppSettings(
            model_provider="baidu",
            baidu_lite_access_token="lite",
            baidu_strong_access_token="strong",
        )
    )
    assert isinstance(llm, BaiduModelRouter)
    assert llm.get_model_for_task("diagnosis").model == "ernie-3.5"
    assert llm.get_model_for_task("summary").model == "ernie-lite"
