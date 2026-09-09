import pytest

from app.config import Settings


def test_extension_is_default_browser_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SELLERSPRITE_BROWSER_MODE", raising=False)
    monkeypatch.delenv("SELLERSPRITE_CDP_URL", raising=False)

    settings = Settings.load()

    assert settings.browser_mode == "extension"
    assert settings.extension_dir.name == "chrome-extension"


def test_cdp_mode_requires_an_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SELLERSPRITE_BROWSER_MODE", "cdp")
    monkeypatch.delenv("SELLERSPRITE_CDP_URL", raising=False)

    with pytest.raises(ValueError, match="SELLERSPRITE_CDP_URL"):
        Settings.load()
