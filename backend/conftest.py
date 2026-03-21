"""
pytest 配置 & 测试数据库 Fixture

⚠️  核心原则：
    - 测试使用独立的 TEST 数据库，绝不连接生产库
    - 测试账号只存在于测试库，测试结束后清理
    - 不得修改生产账号的任何字段（包括密码）
"""
import os
import pytest

# ── 强制使用测试数据库，覆盖任何 .env 里的生产配置 ──────────
os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL",
    "sqlite:///./test_monitor.db"   # 默认 SQLite 测试库，CI 里会覆盖为 MySQL 测试库
)
os.environ["JWT_SECRET"] = "test-only-secret-not-for-production"


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """
    Session 级 fixture：
    1. 建测试库表结构
    2. 创建测试专用账号 test_admin（不影响生产 admin）
    3. 测试结束后删除测试账号，清理测试库
    """
    from db.database import engine, SessionLocal, init_db
    from models.user import User

    # 建表
    init_db()
    db = SessionLocal()

    try:
        # 如已存在则先清理（上次测试未清理的残留）
        existing = db.query(User).filter(User.username == "test_admin").first()
        if existing:
            db.delete(existing)
            db.commit()

        # 创建测试账号
        test_user = User(username="test_admin", role="admin")
        test_user.set_password("test_admin_pw_ci_only")
        db.add(test_user)
        db.commit()

        yield  # 测试运行中

    finally:
        # 清理测试账号
        u = db.query(User).filter(User.username == "test_admin").first()
        if u:
            db.delete(u)
            db.commit()
        db.close()

        # 删除测试 SQLite 文件
        if "sqlite" in os.environ.get("DATABASE_URL", ""):
            import pathlib
            test_db = pathlib.Path("./test_monitor.db")
            if test_db.exists():
                test_db.unlink()
