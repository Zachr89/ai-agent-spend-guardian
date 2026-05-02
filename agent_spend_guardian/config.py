from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "AI Agent Spend Guardian"
    environment: str = "development"
    
    database_url: str = "sqlite+aiosqlite:///./agent_spend.db"
    
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    stripe_secret_key: str
    stripe_publishable_key: str
    stripe_webhook_secret: str
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings():
    return Settings()


settings = get_settings()
