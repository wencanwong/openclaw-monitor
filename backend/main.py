"""
OpenClaw Monitor - 入口
"""
import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from core.config import settings
from db.database import init_db
from routers import auth, stats
from routers import metrics as metrics_router
from routers import alerts as alerts_router
from routers import notify as notify_router


# ── Lifespan ──────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # 启动后台采集器（每 60 秒存一次历史快照 + 评估告警规则）
    from core.collector import collector_loop
    task = asyncio.create_task(collector_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


# ── 应用 ──────────────────────────────────────────────────

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/docs",
    lifespan=lifespan,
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
app.include_router(metrics_router.router)
app.include_router(alerts_router.router)
app.include_router(notify_router.router)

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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=False)
