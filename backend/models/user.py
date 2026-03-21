"""
User 数据模型
"""
import hashlib
import secrets
from datetime import datetime

from sqlalchemy import Column, Integer, String, Boolean, DateTime
from db.database import Base


class User(Base):
    __tablename__ = "users"

    id         = Column(Integer, primary_key=True, index=True)
    username   = Column(String(64), unique=True, index=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    role       = Column(String(32), default="viewer")   # admin / viewer
    is_active  = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    # ── 密码工具 ─────────────────────────────────────────

    @staticmethod
    def hash_password(plain: str) -> str:
        """SHA-256 哈希密码"""
        return hashlib.sha256(plain.encode()).hexdigest()

    def set_password(self, plain: str):
        self.password_hash = self.hash_password(plain)

    def verify_password(self, plain: str) -> bool:
        return self.hash_password(plain) == self.password_hash

    @staticmethod
    def generate_password(length: int = 12) -> str:
        """生成随机安全密码"""
        alphabet = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$"
        return "".join(secrets.choice(alphabet) for _ in range(length))

    def __repr__(self):
        return f"<User id={self.id} username={self.username} role={self.role}>"
