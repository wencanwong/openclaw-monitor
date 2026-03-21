"""
OpenClaw Monitor - 入口
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from core.config import settings
from db.database import init_db
from routers import auth, stats, analysis

# ── 应用 ──────────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/docs",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── 路由 ──────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(stats.router)
app.include_router(analysis.router)

# ── 静态前端 ──────────────────────────────────────────────
_static = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(os.path.join(_static, "assets")):
    app.mount("/assets", StaticFiles(directory=os.path.join(_static, "assets")), name="assets")

@app.get("/")
def index():
    idx = os.path.join(_static, "index.html")
    if os.path.exists(idx):
        return FileResponse(idx)
    return {"name": settings.APP_NAME, "version": settings.APP_VERSION}

# ── 启动事件 ──────────────────────────────────────────────
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app):
    init_db()
    yield

app.router.lifespan_context = lifespan

# legacy kept for compat
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app):
    init_db()
    yield

app.router.lifespan_context = lifespan


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=False)
