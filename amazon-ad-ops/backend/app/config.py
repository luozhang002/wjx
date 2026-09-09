from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _split_csv(value: str) -> tuple[str, ...]:
    return tuple(item.strip() for item in value.split(",") if item.strip())


@dataclass(frozen=True)
class Settings:
    app_name: str
    environment: str
    database_url: str
    cors_origins: tuple[str, ...]
    max_import_bytes: int
    lingxing_configured: bool
    lingxing_base_url: str
    lingxing_gateway_url: str
    lingxing_gateway_configured: bool
    lingxing_mcp_configured: bool
    lingxing_mcp_config_file: Path | None
    lingxing_mcp_server_name: str
    codex_configured: bool
    codex_bin: str
    sellersprite_agent_url: str
    sellersprite_ui_url: str

    @classmethod
    def from_env(cls) -> Settings:
        default_database = f"sqlite+pysqlite:///{PROJECT_ROOT / '.data' / 'amazon-ad-ops.db'}"
        mcp_config_value = os.getenv("LINGXING_MCP_CONFIG_FILE", "").strip()
        gateway_url = os.getenv("LINGXING_GATEWAY_URL", "").strip()
        gateway_key = os.getenv("LINGXING_GATEWAY_API_KEY", "").strip()
        mcp_config_file = Path(mcp_config_value).expanduser() if mcp_config_value else None
        if mcp_config_file and not mcp_config_file.is_absolute():
            mcp_config_file = (PROJECT_ROOT / mcp_config_file).resolve()
        return cls(
            app_name="亚马逊广告智能运营系统",
            environment=os.getenv("AMAZON_AD_OPS_ENV", "development"),
            database_url=os.getenv("AMAZON_AD_OPS_DATABASE_URL", default_database),
            cors_origins=_split_csv(
                os.getenv(
                    "AMAZON_AD_OPS_CORS_ORIGINS",
                    "http://127.0.0.1:5175,http://localhost:5175",
                )
            ),
            max_import_bytes=int(os.getenv("AMAZON_AD_OPS_MAX_IMPORT_BYTES", "10485760")),
            lingxing_configured=bool(
                (os.getenv("LINGXING_APP_ID") and os.getenv("LINGXING_APP_SECRET"))
                or (gateway_url and gateway_key)
            ),
            lingxing_base_url=os.getenv("LINGXING_BASE_URL", "https://openapi.lingxing.com").rstrip(
                "/"
            ),
            lingxing_gateway_url=gateway_url,
            lingxing_gateway_configured=bool(gateway_url and gateway_key),
            lingxing_mcp_configured=bool(
                (mcp_config_file and mcp_config_file.is_file())
                or (os.getenv("LINGXING_MCP_URL") and os.getenv("LINGXING_MCP_KEY"))
            ),
            lingxing_mcp_config_file=mcp_config_file,
            lingxing_mcp_server_name=os.getenv("LINGXING_MCP_SERVER_NAME", "LingXing-MCP").strip(),
            codex_configured=os.getenv("AMAZON_AD_OPS_CODEX_ENABLED", "false").lower()
            in {"1", "true", "yes"},
            codex_bin=os.getenv("CODEX_BIN", "codex").strip() or "codex",
            sellersprite_agent_url=os.getenv(
                "SELLERSPRITE_AGENT_URL", "http://127.0.0.1:8001"
            ).rstrip("/"),
            sellersprite_ui_url=os.getenv("SELLERSPRITE_UI_URL", "http://127.0.0.1:5174").rstrip(
                "/"
            ),
        )


settings = Settings.from_env()
