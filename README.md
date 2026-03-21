# 🦞 OpenClaw Monitor

服务器实时监控面板，前后端严格分离架构。

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | Vue 3 + Vite |
| 后端 | FastAPI + uvicorn |
| 数据库 | MySQL 8.0 (SQLAlchemy ORM) |
| 反向代理 | Nginx |
| 认证 | JWT + 登录限流 |

## 功能

- ⚡ CPU 使用率（总览 + 每核独立）
- 🧠 内存 / Swap 使用率
- 💾 磁盘使用率
- 🌐 网络流量实时速率
- 📋 进程列表（CPU 排序，Top 15）
- 🔐 登录认证（JWT，失败限流）
- 🔄 3 秒自动刷新

## 快速启动

```bash
# 1. 安装后端依赖
pip3 install fastapi uvicorn sqlalchemy pymysql psutil python-jose passlib python-multipart

# 2. 配置环境变量
cp backend/.env.example backend/.env
# 编辑 .env 填入 MySQL 信息

# 3. 初始化数据库
cd backend && python3 db/init_db.py

# 4. 启动后端
uvicorn main:app --host 127.0.0.1 --port 8080

# 5. 构建前端
cd frontend && npm install && npm run build

# 6. 配置 Nginx 反向代理到 80 端口
```

## 项目结构

```
monitor-v2/
├── frontend/          # Vue 3 前端
│   └── src/
│       ├── App.vue
│       ├── api.js
│       └── components/
├── backend/           # FastAPI 后端
│   ├── main.py
│   ├── core/          # 配置 & 安全
│   ├── db/            # 数据库连接 & 初始化
│   ├── models/        # ORM 模型
│   └── routers/       # 路由
└── README.md
```
