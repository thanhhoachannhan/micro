"""Configuration"""

from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SERVICE_NAME: str = "order-service"
    PORT: int = 8004
    DEBUG: bool = False
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres123@localhost:5435/order_db"
    REDIS_HOST: str = "localhost"
    REDIS_PASSWORD: str = "redispass123"
    RABBITMQ_HOST: str = "localhost"
    JWT_SECRET_KEY: str
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

