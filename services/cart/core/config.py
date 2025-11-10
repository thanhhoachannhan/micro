"""Configuration"""

from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SERVICE_NAME: str = "cart-service"
    PORT: int = 8005
    DEBUG: bool = False
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres123@localhost:5436/cart_db"
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = "redispass123"
    REDIS_DB: int = 4
    JWT_SECRET_KEY: str
    LOG_LEVEL: str = "INFO"
    CART_TTL_DAYS: int = 7
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

