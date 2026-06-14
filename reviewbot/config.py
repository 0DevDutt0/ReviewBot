from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    mistral_api_key: str = ""
    mistral_model: str = "codestral-latest"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3-coder:30b"
    github_token: str = ""
    github_webhook_secret: str = ""
    database_url: str = "sqlite+aiosqlite:///./reviewbot.db"
    log_level: str = "INFO"


settings = Settings()
