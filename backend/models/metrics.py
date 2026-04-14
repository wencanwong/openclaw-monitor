"""
指标历史快照模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, Float, DateTime
from db.database import Base


class MetricSnapshot(Base):
    __tablename__ = "metric_snapshots"

    id      = Column(Integer, primary_key=True, index=True)
    ts      = Column(DateTime, default=datetime.utcnow, index=True)
    cpu     = Column(Float)
    memory  = Column(Float)
    disk    = Column(Float)
    net_send = Column(Float)   # bytes/s
    net_recv = Column(Float)   # bytes/s
    load1   = Column(Float)
    load5   = Column(Float)
    load15  = Column(Float)
