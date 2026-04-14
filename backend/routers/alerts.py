"""
告警规则 & 告警事件 API
"""
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from core.security import require_auth, require_admin
from db.database import get_db
from models.alert import AlertRule, AlertEvent
from models.user import User

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


# ── Schemas ───────────────────────────────────────────────

class RuleCreate(BaseModel):
    name: str
    metric: str        # cpu / memory / disk / net_send / net_recv / load1
    operator: str      # gt / gte / lt / lte
    threshold: float
    duration_s: int = 0
    enabled: bool = True


class RuleUpdate(BaseModel):
    name: Optional[str] = None
    metric: Optional[str] = None
    operator: Optional[str] = None
    threshold: Optional[float] = None
    duration_s: Optional[int] = None
    enabled: Optional[bool] = None


class RuleOut(BaseModel):
    id: int
    name: str
    metric: str
    operator: str
    threshold: float
    duration_s: int
    enabled: bool
    created_at: str

    class Config:
        from_attributes = True


class EventOut(BaseModel):
    id: int
    rule_id: Optional[int]
    rule_name: str
    metric: str
    threshold: float
    value: float
    message: str
    status: str
    triggered_at: str
    resolved_at: Optional[str]

    class Config:
        from_attributes = True


# ── 规则 CRUD ─────────────────────────────────────────────

_VALID_METRICS   = {"cpu", "memory", "disk", "net_send", "net_recv", "load1"}
_VALID_OPERATORS = {"gt", "gte", "lt", "lte"}


def _validate_rule(data: RuleCreate | RuleUpdate):
    if hasattr(data, "metric") and data.metric and data.metric not in _VALID_METRICS:
        raise HTTPException(400, f"无效 metric，可选：{_VALID_METRICS}")
    if hasattr(data, "operator") and data.operator and data.operator not in _VALID_OPERATORS:
        raise HTTPException(400, f"无效 operator，可选：{_VALID_OPERATORS}")


@router.get("/rules", response_model=List[RuleOut])
def list_rules(db: Session = Depends(get_db), _: User = Depends(require_auth)):
    rules = db.query(AlertRule).order_by(AlertRule.id.asc()).all()
    return [
        RuleOut(
            id=r.id, name=r.name, metric=r.metric,
            operator=r.operator, threshold=r.threshold,
            duration_s=r.duration_s, enabled=r.enabled,
            created_at=r.created_at.isoformat() if r.created_at else "",
        )
        for r in rules
    ]


@router.post("/rules", response_model=RuleOut, status_code=201)
def create_rule(
    body: RuleCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    _validate_rule(body)
    rule = AlertRule(**body.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return RuleOut(
        id=rule.id, name=rule.name, metric=rule.metric,
        operator=rule.operator, threshold=rule.threshold,
        duration_s=rule.duration_s, enabled=rule.enabled,
        created_at=rule.created_at.isoformat() if rule.created_at else "",
    )


@router.put("/rules/{rule_id}", response_model=RuleOut)
def update_rule(
    rule_id: int,
    body: RuleUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    _validate_rule(body)
    rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not rule:
        raise HTTPException(404, "规则不存在")
    for field, val in body.model_dump(exclude_unset=True).items():
        setattr(rule, field, val)
    db.commit()
    db.refresh(rule)
    return RuleOut(
        id=rule.id, name=rule.name, metric=rule.metric,
        operator=rule.operator, threshold=rule.threshold,
        duration_s=rule.duration_s, enabled=rule.enabled,
        created_at=rule.created_at.isoformat() if rule.created_at else "",
    )


@router.delete("/rules/{rule_id}", status_code=204)
def delete_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not rule:
        raise HTTPException(404, "规则不存在")
    db.delete(rule)
    db.commit()


# ── 告警事件 ──────────────────────────────────────────────

@router.get("/events", response_model=List[EventOut])
def list_events(
    status: Optional[str] = Query(None, pattern="^(active|resolved)$"),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(require_auth),
):
    q = db.query(AlertEvent).order_by(AlertEvent.triggered_at.desc())
    if status:
        q = q.filter(AlertEvent.status == status)
    events = q.limit(limit).all()
    return [
        EventOut(
            id=e.id, rule_id=e.rule_id, rule_name=e.rule_name or "",
            metric=e.metric or "", threshold=e.threshold or 0,
            value=e.value or 0, message=e.message or "",
            status=e.status or "active",
            triggered_at=e.triggered_at.isoformat() if e.triggered_at else "",
            resolved_at=e.resolved_at.isoformat() if e.resolved_at else None,
        )
        for e in events
    ]


@router.patch("/events/{event_id}/resolve", response_model=EventOut)
def resolve_event(
    event_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    event = db.query(AlertEvent).filter(AlertEvent.id == event_id).first()
    if not event:
        raise HTTPException(404, "事件不存在")
    event.status = "resolved"
    event.resolved_at = datetime.utcnow()
    db.commit()
    db.refresh(event)
    return EventOut(
        id=event.id, rule_id=event.rule_id, rule_name=event.rule_name or "",
        metric=event.metric or "", threshold=event.threshold or 0,
        value=event.value or 0, message=event.message or "",
        status=event.status,
        triggered_at=event.triggered_at.isoformat() if event.triggered_at else "",
        resolved_at=event.resolved_at.isoformat() if event.resolved_at else None,
    )


@router.get("/events/count")
def active_count(db: Session = Depends(get_db), _: User = Depends(require_auth)):
    n = db.query(AlertEvent).filter(AlertEvent.status == "active").count()
    return {"active": n}
