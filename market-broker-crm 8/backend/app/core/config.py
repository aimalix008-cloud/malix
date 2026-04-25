import os
from pydantic import BaseModel

class Settings(BaseModel):
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    database_url: str = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/market_broker")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    whatsapp_verify_token: str = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
    whatsapp_access_token: str = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
    whatsapp_phone_number_id: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    ebay_client_id: str = os.getenv("EBAY_CLIENT_ID", "")
    ebay_client_secret: str = os.getenv("EBAY_CLIENT_SECRET", "")
    ebay_marketplace: str = os.getenv("EBAY_MARKETPLACE", "EBAY_US")
    app_url: str = os.getenv("APP_URL", "http://localhost:3000")
    api_url: str = os.getenv("API_URL", "http://localhost:8000")

settings = Settings()
