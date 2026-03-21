"""
认证路由 - 登录 / 注销 / 当前用户信息
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from core.config import settings
from core.security import (
    create_access_token, require_auth,
    check_rate_limit, record_fail, clear_attempts, get_client_ip,
)
from db.database import get_db
from models.user import User

router = APIRouter(prefix="/api/auth", tags=["auth"])


# ── Schemas ──────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    username: str
    role: str

class UserInfo(BaseModel):
    id: int
    username: str
    role: str
    last_login: str | None


# ── Routes ───────────────────────────────────────────────

@router.post("/login", response_model=LoginResponse)
async def login(request: Request, body: LoginRequest, db: Session = Depends(get_db)):
    ip = get_client_ip(request)
    check_rate_limit(ip)

    user = db.query(User).filter(
        User.username == body.username,
        User.is_active == True
    ).first()

    if not user or not user.verify_password(body.password):
        record_fail(ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )

    clear_attempts(ip)

    # 更新最后登录时间
    from datetime import timezone
    user.last_login = datetime.now(timezone.utc)
    db.commit()

    token = create_access_token(user.username)
    return LoginResponse(
        access_token=token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        username=user.username,
        role=user.role,
    )


@router.get("/me", response_model=UserInfo)
def me(current_user: User = Depends(require_auth)):
    return UserInfo(
        id=current_user.id,
        username=current_user.username,
        role=current_user.role,
        last_login=current_user.last_login.isoformat() if current_user.last_login else None,
    )
