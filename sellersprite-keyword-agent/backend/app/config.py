from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    codex_bin: str
    browser_mode: str
    browser_channel: str
    browser_headless: bool
    browser_profile_dir: Path
    browser_cdp_url: str | None
    bridge_token_path: Path
    extension_dir: Path
    output_dir: Path
    max_keywords_limit: int
    cors_origins: tuple[str, ...]

    @classmethod
    def load(cls) -> "Settings":
        profile = Path(os.getenv("SELLERSPRITE_PROFILE_DIR", ".browser-profile"))
        output = Path(os.getenv("SELLERSPRITE_OUTPUT_DIR", "outputs"))
        token_path = Path(os.getenv("SELLERSPRITE_BRIDGE_TOKEN_FILE", ".browser-bridge-token"))
        if not profile.is_absolute():
            profile = PROJECT_ROOT / profile
        if not output.is_absolute():
            output = PROJECT_ROOT / output
        if not token_path.is_absolute():
            token_path = PROJECT_ROOT / token_path
        cdp_url = os.getenv("SELLERSPRITE_CDP_URL", "").strip() or None
        browser_mode = os.getenv("SELLERSPRITE_BROWSER_MODE", "extension").strip().lower()
        if cdp_url:
            browser_mode = "cdp"
        if browser_mode not in {"extension", "persistent", "cdp"}:
            raise ValueError("SELLERSPRITE_BROWSER_MODE 仅支持 extension、persistent 或 cdp")
        if browser_mode == "cdp" and not cdp_url:
            raise ValueError("CDP 模式必须配置 SELLERSPRITE_CDP_URL")
        origins = tuple(
            item.strip()
            for item in os.getenv(
                "SELLERSPRITE_CORS_ORIGINS",
                "http://localhost:5174,http://127.0.0.1:5174",
            ).split(",")
            if item.strip()
        )
        return cls(
            codex_bin=os.getenv("CODEX_BIN", "codex"),
            browser_mode=browser_mode,
            browser_channel=os.getenv("SELLERSPRITE_BROWSER_CHANNEL", "chrome"),
            browser_headless=_bool_env("SELLERSPRITE_HEADLESS", False),
            browser_profile_dir=profile.resolve(),
            browser_cdp_url=cdp_url,
            bridge_token_path=token_path.resolve(),
            extension_dir=(PROJECT_ROOT / "chrome-extension").resolve(),
            output_dir=output.resolve(),
            max_keywords_limit=max(1, int(os.getenv("SELLERSPRITE_MAX_KEYWORDS", "200"))),
            cors_origins=origins,
        )
