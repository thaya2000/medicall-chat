"""
Application configuration.

All runtime configuration is centralized here and loaded from environment
variables (see .env.example). Keeping a single Settings object means every
service imports configuration the same way and nothing reads os.environ
directly outside of this module.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- App ---
    app_name: str = "MediCall AI"
    app_env: str = "development"
    api_v1_prefix: str = "/api"

    # --- Database ---
    database_url: str = "postgresql://postgres:postgres@localhost:5432/medicall_ai"

    # --- OpenAI ---
    openai_api_key: str | None = None
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    # --- Email / notifications ---
    owner_email: str | None = None
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None

    # --- RAG / vector store ---
    chroma_persist_dir: str = "./chroma_store"
    chroma_collection_name: str = "pharmacy_policies"

    # --- Gemini (used to sort messages when no OpenAI key is set) ---
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"

    # --- Chat and staff access ---
    staff_key: str | None = None
    frontend_url: str = "http://localhost:5173"
    pharmacy_name: str = "MediCall Pharmacy"
    chat_link_days: int = 7

    ai_enabled_flag: bool = Field(default=True, validation_alias="AI_ENABLED")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def llm_enabled(self) -> bool:
        """Whether OpenAI can be used."""
        return self.ai_enabled_flag and bool(self.openai_api_key)

    @property
    def gemini_enabled(self) -> bool:
        return self.ai_enabled_flag and bool(self.gemini_api_key)

    @property
    def smtp_enabled(self) -> bool:
        """Whether real SMTP email delivery is configured."""
        return bool(self.smtp_host and self.smtp_user and self.smtp_password)


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance so .env is only parsed once per process."""
    return Settings()
