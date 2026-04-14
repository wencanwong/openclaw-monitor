"""
通知渠道模型（Webhook / 邮件）
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from db.database import Base


class NotifyChannel(Base):
    __tablename__ = "notify_channels"

    id          = Column(Integer, primary_key=True)
    name        = Column(String(64), nullable=False)
    type        = Column(String(16), nullable=False)   # webhook / email
    enabled     = Column(Boolean, default=True)
    config_json = Column(String(1024), default="{}")   # JSON：webhook_url 或邮件参数
    created_at  = Column(DateTime, default=datetime.utcnow)
