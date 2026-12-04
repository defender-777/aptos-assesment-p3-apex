"""
Application configuration from environment variables.
"""
from pydantic_settings import BaseSettings
import logging


class Settings(BaseSettings):
    """Application settings."""
    
    # App settings
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Database settings
    DATABASE_URL: str = "postgresql://apex_user:apex_password@localhost:5432/apex_db"
    DB_ECHO: bool = False
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()


def get_log_level():
    """Convert string log level to logging constant."""
    level_map = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
    }
    return level_map.get(settings.LOG_LEVEL, logging.INFO)
