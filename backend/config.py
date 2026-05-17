"""
Central configuration loaded from .env via pydantic-settings.
"""
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # App
    APP_NAME: str = "RBAC-RAG-Chatbot"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # JWT
    SECRET_KEY: str = "changeme-32-character-secret-key!!"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./rbac_rag.db"

    # Vector Store
    VECTOR_STORE_PATH: str = "./vector_store"
    VECTOR_STORE_TYPE: str = "chroma"      # chroma | faiss

    # Embeddings
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # LLM
    LLM_PROVIDER: str = "GROQ"
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # Documents
    DOCUMENTS_DIR: str = "./documents"
    MAX_FILE_SIZE_MB: int = 20
    ALLOWED_EXTENSIONS: str = "pdf,docx,txt"

    # Chunking
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

    @property
    def allowed_extensions_list(self) -> list[str]:
        return [e.strip() for e in self.ALLOWED_EXTENSIONS.split(",")]

    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()