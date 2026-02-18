"""
Application configuration using Pydantic Settings
"""
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables
    """
    # Application settings
    APP_NAME: str = "Todo App API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Database settings
    MONGODB_URL: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "todoapp"
    
    # JWT settings
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Security settings
    BCRYPT_ROUNDS: int = 12
    
    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    
    # CORS settings
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    
    # WebSocket settings
    WEBSOCKET_ENDPOINT: str = "/ws"
    
    # Environment
    ENVIRONMENT: str = "development"
    
    @property
    def cors_origins(self) -> List[str]:
        """Convert comma-separated ALLOWED_ORIGINS to list"""
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]
    
    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v):
        # Allow default key in development for now
        # if v == "your-secret-key-change-in-production":
        #     raise ValueError("Please change the default JWT secret key")
        return v
    
    model_config = {
        "env_file": [".env"],  # Try both locations
        "case_sensitive": True,
        "extra": "ignore"  # Ignore extra environment variables like migration settings
    }


# Create settings instance
settings = Settings()