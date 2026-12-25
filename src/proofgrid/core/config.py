"""Application configuration read from environment variables only.

No secrets are ever hardcoded. Values default to safe offline operation so the
deterministic core runs without any model-provider credentials.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


def _flag(name: str, default: bool = False) -> bool:
    return _env(name, "1" if default else "0").lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Config:
    app_env: str = _env("APP_ENV", "development")
    app_host: str = _env("APP_HOST", "127.0.0.1")
    app_port: int = int(_env("APP_PORT", "8000"))
    app_debug: bool = _flag("APP_DEBUG", True)

    database_url: str = _env("DATABASE_URL", "sqlite:///./data/proofgrid.sqlite")

    # Directory for uploads, run copies and evidence files. Point this at a
    # persistent disk in production (for example /var/data on Render).
    data_dir: str = _env("PROOFGRID_DATA_DIR", "data")

    demo_mode: bool = _flag("PROOFGRID_DEMO_MODE", True)
    max_retries: int = int(_env("PROOFGRID_MAX_RETRIES", "3"))
    task_timeout_seconds: int = int(_env("PROOFGRID_TASK_TIMEOUT_SECONDS", "300"))
    max_workflows: int = int(_env("PROOFGRID_MAX_WORKFLOWS", "1000"))
    max_file_bytes: int = int(_env("PROOFGRID_MAX_FILE_BYTES", "10485760"))

    # Per-IP request limit: maximum requests per 60-second window. 0 = off.
    # Applied to every route except /health, before the access-key check.
    rate_limit_per_minute: int = int(_env("PROOFGRID_RATE_LIMIT_PER_MINUTE", "120"))
    # Trust the last X-Forwarded-For entry as the client IP. Turn on only when
    # a proxy that overwrites or appends the real client IP sits in front
    # (for example Render). Off by default.
    trust_proxy_headers: bool = _flag("PROOFGRID_TRUST_PROXY_HEADERS", False)

    # Shared access key. Empty = gate off (local development only). When set,
    # every route except /health needs HTTP Basic auth (user "proofgrid",
    # password = key) or the X-ProofGrid-Key header. Required in production.
    access_key: str = _env("PROOFGRID_ACCESS_KEY", "")

    # Comma-separated roots that project intake may read from. Anything outside
    # these roots is rejected so a caller cannot inspect arbitrary host folders.
    allowed_source_roots: tuple[str, ...] = tuple(
        p.strip()
        for p in _env("PROOFGRID_ALLOWED_SOURCE_ROOTS", "evaluation/fixtures,data/uploads").split(",")
        if p.strip()
    )
    # Extra browser origins allowed to call the API. Empty = same-origin only.
    cors_origins: tuple[str, ...] = tuple(
        p.strip() for p in _env("PROOFGRID_CORS_ORIGINS", "").split(",") if p.strip()
    )

    model_provider: str = _env("PROOFGRID_MODEL_PROVIDER", "none")
    ollama_host: str = _env("OLLAMA_HOST", "http://localhost:11434")
    openrouter_api_key: str | None = _env("OPENROUTER_API_KEY", "") or None
    nvidia_nim_base_url: str | None = _env("NVIDIA_NIM_BASE_URL", "") or None
    nvidia_nim_api_key: str | None = _env("NVIDIA_NIM_API_KEY", "") or None
    proofgrid_model: str = _env("PROOFGRID_MODEL", "")

    def data_path(self, *parts: str) -> Path:
        return Path(self.data_dir).joinpath(*parts)

    def model_configured(self) -> bool:
        return self.model_provider != "none" and bool(
            {
                "ollama": self.ollama_host,
                "openrouter": self.openrouter_api_key,
                "nvidia_nim": self.nvidia_nim_api_key,
            }.get(self.model_provider)
        )


config = Config()
