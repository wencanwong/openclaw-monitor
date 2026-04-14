"""
告警规则 & 告警事件模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime, ForeignKey
from db.database import Base


class AlertRule(Base):
    __tablename__ = "alert_rules"

    id          = Column(Integer, primary_key=True)
    name        = Column(String(128), nullable=False)
    metric      = Column(String(32), nullable=False)   # cpu / memory / disk / net_send / net_recv / load1
    operator    = Column(String(4), nullable=False)    # gt / lt / gte / lte
    threshold   = Column(Float, nullable=False)
    duration_s  = Column(Integer, default=0)           # 0 = 立即触发；>0 = 持续 n 秒才告警
    enabled     = Column(Boolean, default=True)
    created_at  = Column(DateTime, default=datetime.utcnow)


class AlertEvent(Base):
    __tablename__ = "alert_events"

    id           = Column(Integer, primary_key=True)
    rule_id      = Column(Integer, ForeignKey("alert_rules.id", ondelete="SET NULL"), nullable=True)
    rule_name    = Column(String(128))
    metric       = Column(String(32))
    threshold    = Column(Float)
    value        = Column(Float)
    message      = Column(String(256))
    status       = Column(String(16), default="active")   # active / resolved
    triggered_at = Column(DateTime, default=datetime.utcnow, index=True)
    resolved_at  = Column(DateTime, nullable=True)
