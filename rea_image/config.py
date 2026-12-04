"""Runtime configuration. No secrets are hardcoded."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from .errors import ConfigError
from .util import env_float, env_int


@dataclass
class Settings:
    analysis_max_side: int = 1600
    cache_dir: Path = field(default_factory=lambda: Path.home() / ".cache" / "rea-image")
    env_files: list[str] = field(default_factory=list)


@dataclass
class ProviderConfig:
    provider: str
    base_url: str
    api_key: str
    models: list[str]
    timeout: float = 120.0
    max_tokens: int = 4000
    max_side: int = 1600
    cache_dir: Path | None = None

    @property
    def model(self) -> str:
        return self.models[0] if self.models else ""

    @classmethod
    def from_env(cls, *, required: bool = False) -> "ProviderConfig | None":
        provider = os.getenv("REA_IMAGE_VLM_PROVIDER", "").strip().lower()
        openai_base = os.getenv("REA_IMAGE_VLM_BASE_URL", "").strip().rstrip("/")
        openai_key = os.getenv("REA_IMAGE_VLM_API_KEY", "").strip()
        openai_models = [m.strip() for m in os.getenv("REA_IMAGE_VLM_MODEL", "").split(",") if m.strip()]
        gemini_key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
        gemini_model = os.getenv("REA_IMAGE_GEMINI_MODEL", "gemini-2.0-flash").strip()

        if not provider:
            if openai_base and openai_key and openai_models:
                provider = "openai"
            elif gemini_key:
                provider = "gemini"

        if not provider:
            if required:
                raise ConfigError(
                    "no vision provider configured: set REA_IMAGE_VLM_PROVIDER plus its credentials "
                    "(see .env.example), or use the agent review workflow"
                )
            return None

        if provider not in ("openai", "gemini"):
            raise ConfigError(f"REA_IMAGE_VLM_PROVIDER must be 'openai' or 'gemini', got {provider!r}")

        try:
            timeout = env_float("REA_IMAGE_VLM_TIMEOUT", 120.0)
            max_tokens = env_int("REA_IMAGE_VLM_MAX_TOKENS", 4000, minimum=256, maximum=64000)
            max_side = env_int("REA_IMAGE_VLM_MAX_SIDE", 1600, minimum=256, maximum=8192)
        except ValueError as exc:
            raise ConfigError(str(exc)) from exc
        if timeout <= 0:
            raise ConfigError("REA_IMAGE_VLM_TIMEOUT must be greater than zero")

        cache_raw = os.getenv("REA_IMAGE_CACHE_DIR", "").strip()
        cache_dir = Path(cache_raw).expanduser() if cache_raw else Path.home() / ".cache" / "rea-image"

        if provider == "openai":
            if not openai_base:
                raise ConfigError("REA_IMAGE_VLM_BASE_URL is required for the openai provider")
            if not openai_key:
                raise ConfigError("REA_IMAGE_VLM_API_KEY is required for the openai provider")
            if not openai_models:
                raise ConfigError("REA_IMAGE_VLM_MODEL is required for the openai provider")
            return cls(
                provider="openai",
                base_url=openai_base,
                api_key=openai_key,
                models=openai_models,
                timeout=timeout,
                max_tokens=max_tokens,
                max_side=max_side,
                cache_dir=cache_dir,
            )

        if not gemini_key:
            raise ConfigError("GEMINI_API_KEY (or GOOGLE_API_KEY) is required for the gemini provider")
        if not gemini_model:
            raise ConfigError("REA_IMAGE_GEMINI_MODEL must not be empty")
        return cls(
            provider="gemini",
            base_url="https://generativelanguage.googleapis.com/v1beta",
            api_key=gemini_key,
            models=[gemini_model],
            timeout=timeout,
            max_tokens=max_tokens,
            max_side=max_side,
            cache_dir=cache_dir,
        )

    def describe(self) -> str:
        host = self.base_url.split("://", 1)[-1].split("/", 1)[0]
        return f"{self.provider}:{','.join(self.models)} @ {host}"


def get_settings() -> Settings:
    try:
        max_side = env_int("REA_IMAGE_ANALYSIS_MAX_SIDE", 1600, minimum=256, maximum=8192)
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    cache_raw = os.getenv("REA_IMAGE_CACHE_DIR", "").strip()
    cache = Path(cache_raw).expanduser() if cache_raw else Path.home() / ".cache" / "rea-image"
    return Settings(analysis_max_side=max_side, cache_dir=cache)
