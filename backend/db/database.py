"""
数据库连接 & Session 管理（SQLAlchemy + MySQL）
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from core.config import settings

# MySQL 不需要 check_same_thread
_connect_args = {}
if "sqlite" in settings.DATABASE_URL:
    _connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=_connect_args,
    pool_size=10,
    max_overflow=20,
    pool_recycle=3600,   # 每小时回收连接，防止 MySQL 断开
    pool_pre_ping=True,  # 使用前 ping，自动重连
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from models import user, metrics, alert, notify  # noqa
    Base.metadata.create_all(bind=engine)
