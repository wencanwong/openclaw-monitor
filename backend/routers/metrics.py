"""
指标历史 API
GET /api/metrics/history?range=1h|6h|24h|7d
"""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List

from core.security import require_auth
from db.database import get_db
from models.metrics import MetricSnapshot
from models.user import User

router = APIRouter(prefix="/api/metrics", tags=["metrics"])

_RANGE_MAP = {
    "1h":  timedelta(hours=1),
    "6h":  timedelta(hours=6),
    "24h": timedelta(hours=24),
    "7d":  timedelta(days=7),
}


class SnapshotItem(BaseModel):
    ts: str
    cpu: float
    memory: float
    disk: float
    net_send: float
    net_recv: float
    load1: float


@router.get("/history", response_model=List[SnapshotItem])
def get_history(
    range: str = Query("1h", pattern="^(1h|6h|24h|7d)$"),
    db: Session = Depends(get_db),
    _: User = Depends(require_auth),
):
    delta = _RANGE_MAP.get(range, timedelta(hours=1))
    since = datetime.utcnow() - delta

    rows: list[MetricSnapshot] = (
        db.query(MetricSnapshot)
        .filter(MetricSnapshot.ts >= since)
        .order_by(MetricSnapshot.ts.asc())
        .all()
    )

    # 当数据点过多时做降采样（最多返回 300 个点）
    MAX_POINTS = 300
    if len(rows) > MAX_POINTS:
        step = len(rows) // MAX_POINTS
        rows = rows[::step]

    return [
        SnapshotItem(
            ts=r.ts.isoformat() if r.ts else "",
            cpu=r.cpu or 0,
            memory=r.memory or 0,
            disk=r.disk or 0,
            net_send=r.net_send or 0,
            net_recv=r.net_recv or 0,
            load1=r.load1 or 0,
        )
        for r in rows
    ]
