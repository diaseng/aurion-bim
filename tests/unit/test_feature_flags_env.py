from __future__ import annotations

from apps.core.config import get_runtime_config, normalize_environment, resolve_feature_flags_for_env


def test_normalize_environment_aliases():
    assert normalize_environment("dev") == "dev"
    assert normalize_environment("development") == "dev"
    assert normalize_environment("stage") == "staging"
    assert normalize_environment("staging") == "staging"
    assert normalize_environment("prod") == "prod"
    assert normalize_environment("production") == "prod"
    assert normalize_environment("unknown") == "dev"


def test_feature_flags_environment_specific_override(monkeypatch):
    monkeypatch.setenv("AURION_ENV", "production")
    monkeypatch.setenv("AURION_FEATURE_FLAGS", '{"ENABLE_AI": false, "ENABLE_SIMULATION": true}')
    monkeypatch.setenv("AURION_FEATURE_FLAGS_PROD", "ENABLE_SIMULATION=false,ENABLE_PLUGINS=false")

    cfg = get_runtime_config()
    flags = cfg["feature_flags"]

    assert cfg["aurion_env"] == "prod"
    assert flags["ENABLE_AI"] is False
    assert flags["ENABLE_SIMULATION"] is False
    assert flags["ENABLE_PLUGINS"] is False


def test_unknown_environment_falls_back_to_dev(monkeypatch):
    monkeypatch.setenv("AURION_ENV", "qa")
    monkeypatch.setenv("AURION_FEATURE_FLAGS", "")
    monkeypatch.setenv("AURION_FEATURE_FLAGS_DEV", "ENABLE_AI=false")

    flags = resolve_feature_flags_for_env("qa")
    cfg = get_runtime_config()

    assert cfg["aurion_env"] == "dev"
    assert flags["ENABLE_AI"] is False
    assert flags["ENABLE_SIMULATION"] is True
    assert flags["ENABLE_PLUGINS"] is True
