"""Configuration management for RAG Chatbot."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Google API
    google_api_key: str
    google_client_id: str
    google_client_secret: str
    google_drive_folder_id: str
    
    # Supabase
    supabase_url: str
    supabase_key: str
    
    # Server
    port: int = 8000
    
    # RAG Configuration
    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k_results: int = 5
    embedding_dimension: int = 768
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
