from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/settings.py -> the repo root, where `.env` lives.
REPO_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = REPO_ROOT / ".env"

# Some SDKs (Langfuse) read their keys straight from os.environ, not from
# Settings, so the file has to be loaded into the environment as well.
load_dotenv(ENV_FILE)


class Settings(BaseSettings):
    """`database_url` / `env` / `openai_api_key` are required - no in-code
    fallback. Missing one crashes on startup with a clear pydantic error
    instead of silently running against the wrong DB or without a real key.
    The rest are tuning knobs with sane defaults.

    All values come from real env vars or `.env` - see `.env.example`. In a
    container there is no `.env`; the platform sets the variables instead."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    database_url: str
    env: str
    openai_api_key: str
    openai_api_base_url: str | None = None
    allowed_origins: str = "http://localhost:3000"

    tavily_api_key: str = ""

    scout_model: str = "gemini-3.5-flash-lite"
    research_model: str = "gemini-3.5-flash-lite"
    synthesis_model: str = "gemini-3.5-flash-lite"
    judge_model: str = "gemini-3.5-flash-lite"

    scout_max_articles: int = Field(default=5, ge=1)

    research_concurrency: int = 3
    synthesis_concurrency: int = 2
    research_max_tool_calls: int = 6

    # Low on purpose: repeated runs on the same input should score alike.
    judge_temperature: float = 0.0
    research_temperature: float = 0.2

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


settings = Settings()
