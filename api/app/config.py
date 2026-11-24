from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = ""        # psique_app (api)
    database_url_owner: str = ""  # psique_owner (migração e ingestão)
    secret_key: str = Field(min_length=32)  # obrigatório
    ambiente: str = "producao"
    ollama_url: str = "http://host.docker.internal:11434"
    ollama_modelo: str = "qwen2.5:3b"


settings = Settings()
