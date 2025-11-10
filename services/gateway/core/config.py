from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SERVICE_NAME: str = "api-gateway"
    PORT: int = 3000
    JWT_SECRET_KEY: str = "dev-secret-key-change-in-production-min-32-chars-12345678"
    LOG_LEVEL: str = "INFO"
    
    # Service URLs
    AUTH_SERVICE_URL: str = "http://localhost:8001"
    USER_SERVICE_URL: str = "http://localhost:8002"
    PRODUCT_SERVICE_URL: str = "http://localhost:8003"
    ORDER_SERVICE_URL: str = "http://localhost:8004"
    CART_SERVICE_URL: str = "http://localhost:8005"
    PAYMENT_SERVICE_URL: str = "http://localhost:8006"
    INVENTORY_SERVICE_URL: str = "http://localhost:8007"
    NOTIFICATION_SERVICE_URL: str = "http://localhost:8008"
    REVIEW_SERVICE_URL: str = "http://localhost:8009"
    
    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

