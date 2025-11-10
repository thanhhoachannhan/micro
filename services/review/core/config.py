from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SERVICE_NAME: str = "review-service"
    PORT: int = 8009
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres123@localhost:5439/review_db"
    JWT_SECRET_KEY: str = "dev-secret-key-change-in-production-min-32-chars-12345678"
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

