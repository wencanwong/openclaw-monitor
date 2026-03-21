"""
全局配置 - 从 .env 读取
"""
import os
from pathlib import Path

# 加载 .env
_env_file = Path(__file__).parent.parent / ".env"
if _env_file.exists():
    for line in _env_file.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


class Settings:
    # JWT
    JWT_SECRET: str = os.getenv("JWT_SECRET", "please-change-this-secret")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    # 数据库
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./monitor.db")

    # 限流
    MAX_LOGIN_ATTEMPTS: int = int(os.getenv("MAX_LOGIN_ATTEMPTS", "5"))
    LOCKOUT_MINUTES: int = int(os.getenv("LOCKOUT_MINUTES", "15"))

    # 应用
    APP_NAME: str = "OpenClaw Monitor"
    APP_VERSION: str = "3.0.0"


settings = Settings()
