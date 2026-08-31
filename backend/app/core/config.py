from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- database ---
    database_url: str = "postgresql+psycopg2://salespilot:salespilot_dev_password@localhost:5433/salespilot"
    nvidia_api_key: str = ""
    llm_base_url: str = "https://integrate.api.nvidia.com/v1"
    llm_model: str = "nvidia/nemotron-3-super-120b-a12b"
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
