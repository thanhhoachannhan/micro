from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SERVICE_NAME: str = "inventory-service"
    PORT: int = 8007
    DATABASE_URL: str
    JWT_SECRET_KEY: str
    LOG_LEVEL: str = "INFO"
    LOW_STOCK_THRESHOLD: int = 10
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

