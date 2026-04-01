from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    admin_username: str = "admin"
    admin_password: str = "admin123"
    registry_url: str = "http://registry:5000"
    external_url: str = "https://localhost:688"
    database_path: str = "/data/db/miniregistry.db"
    secret_key: str = "change-me-in-production"

    # JWT 配置
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440  # 24小时

    # Token 认证服务名称
    token_service: str = "mini-registry"
    token_issuer: str = "mini-registry"

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
