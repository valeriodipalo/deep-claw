from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    telegram_bot_token: str = Field(..., alias="TELEGRAM_BOT_TOKEN")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_transcription_model: str = Field(
        default="gpt-4o-mini-transcribe",
        alias="OPENAI_TRANSCRIPTION_MODEL",
    )
    openai_transcription_language: str | None = Field(
        default="it",
        alias="OPENAI_TRANSCRIPTION_LANGUAGE",
    )
    agno_model_id: str = Field(default="gpt-5.2", alias="AGNO_MODEL_ID")
    agno_db_file: str = Field(default="tmp/agents.db", alias="AGNO_DB_FILE")
    agno_enable_agentic_memory: bool = Field(
        default=True,
        alias="AGNO_ENABLE_AGENTIC_MEMORY",
    )
    agno_update_memory_on_run: bool = Field(
        default=False,
        alias="AGNO_UPDATE_MEMORY_ON_RUN",
    )
    agent_mode: str = Field(default="agno", alias="AGENT_MODE")
    telegram_allowed_chat_ids: str | None = Field(
        default=None,
        alias="TELEGRAM_ALLOWED_CHAT_IDS",
    )

    @property
    def allowed_chat_ids(self) -> set[int]:
        if not self.telegram_allowed_chat_ids:
            return set()

        return {
            int(item.strip())
            for item in self.telegram_allowed_chat_ids.split(",")
            if item.strip()
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
