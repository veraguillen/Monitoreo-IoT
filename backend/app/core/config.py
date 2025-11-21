# c:\Users\veram\OneDrive\Escritorio\PharmaWatch\backend\app\core\config.py

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import PostgresDsn, validator, HttpUrl
from typing import Optional, List, Any
from dotenv import load_dotenv
import os

# Cargar variables de entorno desde .env
load_dotenv()
class Settings(BaseSettings):
    PROJECT_NAME: str = "PharmaWatch"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    VITE_API_BASE_URL: str
    POSTGRES_SERVER: str
    DATABASE_URL: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    SQLALCHEMY_DATABASE_URI: Optional[PostgresDsn] = None
    
    API_BASE_URL: HttpUrl
    OPENROUTER_API_KEY: str
    OPENROUTER_MODEL: str # Añade default si quieres: = "meta-llama/llama-3.2-11b-vision-instruct:free"

    SYSTEM_ID: str  
    ACCESS_KEY: str  



    @validator("SQLALCHEMY_DATABASE_URI", pre=True)
    def assemble_db_connection(cls, v: Optional[str], values: dict[str, Any]) -> Any:
        if isinstance(v, str) and v.strip():
            return v
        return PostgresDsn.build(
            scheme="postgresql",
            username=values.get("POSTGRES_USER"),
            password=values.get("POSTGRES_PASSWORD"),
            host=values.get("POSTGRES_SERVER"),
            path=f"/{values.get('POSTGRES_DB') or ''}"
        )
    
    class Config:
        env_file = ".env"

settings = Settings()

def get_settings() -> Settings:
    return settings