from pydantic_settings import BaseSettings, SettingsConfigDict
import os
from pathlib import Path

BASE_DIR = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Settings(BaseSettings):
    # LLM config
    openai_api_key: str
    model_name: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536         # must match Pinecone index dimensions

    # Pinecone config
    pinecone_api_key: str
    pinecone_index_name: str = "sopchatbot"

    model_config = SettingsConfigDict(env_file=str(BASE_DIR / ".env"))


settings = Settings()
