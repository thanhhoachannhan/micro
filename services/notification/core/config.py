from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SERVICE_NAME: str = "notification-service"
    PORT: int = 8008
    JWT_SECRET_KEY: str
    LOG_LEVEL: str = "INFO"
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

