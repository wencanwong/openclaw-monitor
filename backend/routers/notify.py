"""
通知渠道 API（Webhook / 邮件）
"""
import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from core.security import require_auth, require_admin
from db.database import get_db
from models.notify import NotifyChannel
from models.user import User

router = APIRouter(prefix="/api/notify", tags=["notify"])


# ── Schemas ───────────────────────────────────────────────

class ChannelCreate(BaseModel):
    name: str
    type: str          # webhook / email
    enabled: bool = True
    config: dict = {}  # 前端传 dict，存 JSON


class ChannelUpdate(BaseModel):
    name: Optional[str] = None
    enabled: Optional[bool] = None
    config: Optional[dict] = None


class ChannelOut(BaseModel):
    id: int
    name: str
    type: str
    enabled: bool
    config: dict
    created_at: str


def _to_out(ch: NotifyChannel) -> ChannelOut:
    try:
        cfg = json.loads(ch.config_json or "{}")
    except Exception:
        cfg = {}
    return ChannelOut(
        id=ch.id, name=ch.name, type=ch.type,
        enabled=ch.enabled, config=cfg,
        created_at=ch.created_at.isoformat() if ch.created_at else "",
    )


# ── CRUD ─────────────────────────────────────────────────

@router.get("/channels", response_model=List[ChannelOut])
def list_channels(db: Session = Depends(get_db), _: User = Depends(require_auth)):
    channels = db.query(NotifyChannel).order_by(NotifyChannel.id.asc()).all()
    return [_to_out(c) for c in channels]


@router.post("/channels", response_model=ChannelOut, status_code=201)
def create_channel(
    body: ChannelCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    if body.type not in ("webhook", "email"):
        raise HTTPException(400, "type 只能是 webhook 或 email")
    ch = NotifyChannel(
        name=body.name,
        type=body.type,
        enabled=body.enabled,
        config_json=json.dumps(body.config, ensure_ascii=False),
    )
    db.add(ch)
    db.commit()
    db.refresh(ch)
    return _to_out(ch)


@router.put("/channels/{ch_id}", response_model=ChannelOut)
def update_channel(
    ch_id: int,
    body: ChannelUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    ch = db.query(NotifyChannel).filter(NotifyChannel.id == ch_id).first()
    if not ch:
        raise HTTPException(404, "渠道不存在")
    if body.name is not None:
        ch.name = body.name
    if body.enabled is not None:
        ch.enabled = body.enabled
    if body.config is not None:
        ch.config_json = json.dumps(body.config, ensure_ascii=False)
    db.commit()
    db.refresh(ch)
    return _to_out(ch)


@router.delete("/channels/{ch_id}", status_code=204)
def delete_channel(
    ch_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    ch = db.query(NotifyChannel).filter(NotifyChannel.id == ch_id).first()
    if not ch:
        raise HTTPException(404, "渠道不存在")
    db.delete(ch)
    db.commit()


@router.post("/channels/{ch_id}/test")
async def test_channel(
    ch_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    ch = db.query(NotifyChannel).filter(NotifyChannel.id == ch_id).first()
    if not ch:
        raise HTTPException(404, "渠道不存在")
    from core.collector import _send_email
    from models.alert import AlertEvent
    from datetime import datetime

    # 构造测试事件
    dummy = AlertEvent(
        id=0, rule_id=None, rule_name="测试",
        metric="cpu", threshold=80.0, value=99.0,
        message="这是一条来自 OpenClaw Monitor 的测试通知",
        status="active",
        triggered_at=datetime.utcnow(),
        resolved_at=None,
    )
    try:
        import json, httpx
        cfg: dict = json.loads(ch.config_json or "{}")
        if ch.type == "webhook":
            url = cfg.get("url", "").strip()
            if not url:
                raise HTTPException(400, "Webhook URL 未配置")
            body_str = cfg.get("body_template", "").strip()
            if not body_str:
                body_str = json.dumps({
                    "msgtype": "text",
                    "text": {"content": f"[OpenClaw 测试]\n{dummy.message}"},
                }, ensure_ascii=False)
            else:
                body_str = body_str.replace("{{message}}", dummy.message)
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(url, content=body_str, headers={"Content-Type": "application/json"})
            return {"ok": True, "status_code": resp.status_code}
        elif ch.type == "email":
            import asyncio
            await asyncio.get_event_loop().run_in_executor(None, _send_email, cfg, dummy.message)
            return {"ok": True}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(500, f"发送失败：{exc}")
