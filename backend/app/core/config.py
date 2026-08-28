"""
App configuration.

Normal Python code, not AI. Pydantic-settings reads values from the
.env file (or real environment variables) once, validates their types,
and gives the rest of the app a single typed object to import instead
of scattering os.getenv() calls everywhere.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- database ---
    database_url: str = "postgresql+psycopg2://salespilot:salespilot_dev_password@localhost:5433/salespilot"

    # --- llm (used starting Phase 5) ---
    # NVIDIA NIM's hosted API is OpenAI-compatible: same request/response
    # shape as OpenAI's API, just a different base_url and API key. This
    # lets us use the standard `openai` Python SDK against NVIDIA's models
    # instead of a NVIDIA-specific client library.
    nvidia_api_key: str = ""
    llm_base_url: str = "https://integrate.api.nvidia.com/v1"
    # Nemotron Super is a "reasoning model": it separates its internal
    # chain-of-thought into a reasoning_content field and puts the final
    # answer in content. We only ever read content, so the user never
    # sees the model's scratch-work - it just gets the answer.
    llm_model: str = "nvidia/nemotron-3-super-120b-a12b"
    # Separate embedding model used only by the RAG system (Phase 11) -
    # turns text into a list of numbers for similarity search, a
    # completely different job from the chat model above.
    embedding_model: str = "nvidia/nemotron-3-embed-1b"

    # --- app ---
    environment: str = "development"
    cors_origins: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


# Imported once and reused everywhere (settings.database_url, settings.nvidia_api_key, ...)
settings = Settings()
