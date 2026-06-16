from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    PROJECT_NAME: str = "LAN Enterprise Platform"
    SECRET_KEY: str = "SUPER_SECRET_LAN_KEY_DO_NOT_LEAK"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    DATABASE_URL: str = "sqlite:///./lan_system.db"
    STORAGE_PATH: str = "./storage"
    ALLOWED_NETWORKS: List[str] = ["127.0.0.1", "192.168.0.0/16", "10.0.0.0/8"]
    
    class Config:
        env_file = ".env"

settings = Settings()
