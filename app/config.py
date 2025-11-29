from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/medicine_delivery"
    
    # JWT
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # SMS API
    MOBIZON_API_KEY: str = "kzac29d04331f2c2744ee5f07cab57169c55735f6f66bf1c13d6f958ac3c667508ee59"
    MOBIZON_API_URL: str = "https://api.mobizon.kz/service/message/SendSmsMessage"
    
    # App
    APP_NAME: str = "Medicine Delivery"
    DEBUG: bool = False
    
    class Config:
        env_file = ".env"

settings = Settings()