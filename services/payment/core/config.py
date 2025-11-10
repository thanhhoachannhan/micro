from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SERVICE_NAME: str = "payment-service"
    PORT: int = 8006
    DATABASE_URL: str
    JWT_SECRET_KEY: str
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

