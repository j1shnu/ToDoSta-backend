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
    ENVIRONMENT: str = "development"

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
    TRUSTED_PROXIES: str = ""  # Comma-separated list of trusted proxy IPs (e.g. "10.0.0.1,10.0.0.2")

    # CORS settings
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # WebSocket settings
    WEBSOCKET_ENDPOINT: str = "/ws"
    
    @property
    def cors_origins(self) -> List[str]:
        """Convert comma-separated ALLOWED_ORIGINS to list"""
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]
    
    @property
    def trusted_proxy_set(self) -> set:
        """Convert comma-separated TRUSTED_PROXIES to a set"""
        if not self.TRUSTED_PROXIES:
            return set()
        return {ip.strip() for ip in self.TRUSTED_PROXIES.split(",") if ip.strip()}

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v, info):
        env = info.data.get("ENVIRONMENT", "development") if info.data else "development"
        if env != "development" and (not v or len(v) < 32):
            raise ValueError(
                "JWT_SECRET_KEY must be at least 32 characters in non-development environments"
            )
        return v
    
    model_config = {
        "env_file": [".env"],  # Try both locations
        "case_sensitive": True,
        "extra": "ignore"  # Ignore extra environment variables like migration settings
    }


# Create settings instance
settings = Settings()