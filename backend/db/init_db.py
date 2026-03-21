"""
数据库初始化脚本
- 建表
- 创建初始 admin 用户（随机密码）
- 若 admin 已存在则跳过
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db.database import engine, SessionLocal, init_db
from models.user import User


def seed():
    init_db()
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.username == "admin").first()
        if existing:
            print("✅ admin 用户已存在，跳过初始化")
            print(f"   username : admin")
            print(f"   role     : {existing.role}")
            return

        # 生成随机密码
        password = User.generate_password(14)

        admin = User(username="admin", role="admin")
        admin.set_password(password)
        db.add(admin)
        db.commit()
        db.refresh(admin)

        print("=" * 50)
        print("🎉 数据库初始化完成！")
        print("=" * 50)
        print(f"  用户名  : admin")
        print(f"  密码    : {password}")
        print(f"  角色    : admin")
        print(f"  ID      : {admin.id}")
        print("=" * 50)
        print("⚠️  请立即保存密码，此后不再显示！")
        print("=" * 50)

    finally:
        db.close()


if __name__ == "__main__":
    seed()
