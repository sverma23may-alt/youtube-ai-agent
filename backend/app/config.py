"""Application configuration loaded from environment / .env file."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the YouTube AI Agent backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "YouTube AI Agent"
    environment: str = "development"
    log_level: str = "INFO"

    # Database: SQLite for development, PostgreSQL-ready via URL override.
    database_url: str = "sqlite:///./youtube_agent.db"

    # Research providers (comma separated names enabled at runtime).
    research_providers: str = "google_trends,youtube_search,google_news"
    research_max_results: int = 20
    research_min_trend_score: int = 10
    research_language: str = "en"

    # Planning thresholds.
    planning_min_priority: int = 50
    planning_top_n: int = 5

    # Script generation provider (nemotron | gemini | openai | claude | hy3).
    script_provider: str = "nemotron"
    script_temperature: float = 0.7
    script_max_tokens: int = 1024
    script_timeout: int = 30
    script_voice_style: str = ""
    script_nemotron_endpoint: str | None = None
    script_nemotron_api_key: str | None = None
    script_nemotron_model: str = "nemotron-1"
    script_gemini_api_key: str | None = None
    script_gemini_model: str = "gemini-2.5-flash-lite"

    # Production (Sprint 4): job queue / worker / renderer.
    production_renderer: str = "shorts_factory_mock"
    production_storage_path: str = "artifacts"
    production_storage_backend: str = "local"
    production_max_retries: int = 1
    production_asset_provider: str = "mock"
    production_voice_provider: str = "mock"
    production_voice: str = "default"
    production_subtitle_provider: str = "mock"

    # YouTube Upload (Sprint 5): OAuth2 and API settings.
    youtube_client_id: str | None = None
    youtube_client_secret: str | None = None
    youtube_refresh_token: str | None = None
    youtube_token_file: str = "backend/data/youtube_token.json"
    youtube_category_id: str = "22"  # People & Blogs

    # External API keys (optional; providers degrade gracefully when missing).
    google_api_key: str | None = None
    youtube_api_key: str | None = None
    google_trends_endpoint: str = "https://trends.google.com/trends/api/explore"
    google_news_endpoint: str = "https://news.google.com/rss/search"

    # YouTube OAuth2 (for uploads).
    youtube_client_id: str | None = None
    youtube_client_secret: str | None = None
    youtube_refresh_token: str | None = None
    youtube_token_file: str = "backend/data/youtube_token.json"

    @property
    def enabled_providers(self) -> list[str]:
        """Return the list of enabled research provider names."""
        return [name.strip() for name in self.research_providers.split(",") if name.strip()]

    def as_dict(self) -> dict[str, Any]:
        """Return primitive configuration for injection into agents."""
        return {
            "research.max_results": self.research_max_results,
            "research.min_trend_score": self.research_min_trend_score,
            "research.language": self.research_language,
            "research.enabled_providers": self.enabled_providers,
            "planning.min_priority": self.planning_min_priority,
            "planning.top_n": self.planning_top_n,
            "script.provider": self.script_provider,
            "script.temperature": self.script_temperature,
            "script.max_tokens": self.script_max_tokens,
            "script.timeout": self.script_timeout,
            "script.voice_style": self.script_voice_style,
            "script.nemotron.endpoint": self.script_nemotron_endpoint,
            "script.nemotron.api_key": self.script_nemotron_api_key,
            "script.nemotron.model": self.script_nemotron_model,
            "script.gemini.api_key": self.script_gemini_api_key,
            "script.gemini.model": self.script_gemini_model,
            "production.renderer": self.production_renderer,
            "production.storage_path": self.production_storage_path,
            "production.storage_backend": self.production_storage_backend,
            "production.max_retries": self.production_max_retries,
            "production.asset_provider": self.production_asset_provider,
            "production.voice_provider": self.production_voice_provider,
            "production.voice": self.production_voice,
            "production.subtitle_provider": self.production_subtitle_provider,
            "youtube.client_id": self.youtube_client_id,
            "youtube.client_secret": self.youtube_client_secret,
            "youtube.refresh_token": self.youtube_refresh_token,
            "youtube.token_file": self.youtube_token_file,
            "youtube.category_id": self.youtube_category_id,
            "google.api_key": self.google_api_key,
            "youtube.api_key": self.youtube_api_key,
            "google.trends_endpoint": self.google_trends_endpoint,
            "google.news_endpoint": self.google_news_endpoint,
            "youtube.client_id": self.youtube_client_id,
            "youtube.client_secret": self.youtube_client_secret,
            "youtube.refresh_token": self.youtube_refresh_token,
            "youtube.token_file": self.youtube_token_file,
        }


@lru_cache
def get_settings() -> Settings:
    """Return a cached application settings instance."""
    return Settings()
