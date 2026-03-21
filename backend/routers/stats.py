"""
系统监控数据路由
"""
import time
import datetime
import platform
import sys

import psutil
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import List

from core.security import require_auth
from models.user import User

router = APIRouter(prefix="/api", tags=["stats"])

_net_snapshot = {"last": None, "time": None}


# ── Schemas ──────────────────────────────────────────────

class CpuInfo(BaseModel):
    percent: float
    percent_total: float
    cores: int
    threads: int
    freq_mhz: float
    per_core: List[float]
    model: str            # CPU 型号

class MemoryInfo(BaseModel):
    percent: float
    used: int
    total: int
    available: int
    swap_used: int
    swap_total: int

class DiskInfo(BaseModel):
    percent: float
    used: int
    total: int
    free: int

class NetworkInfo(BaseModel):
    bytes_sent: int
    bytes_recv: int
    connections: int
    send_rate: float
    recv_rate: float

class LoadInfo(BaseModel):
    m1: float
    m5: float
    m15: float

class SystemInfo(BaseModel):
    hostname: str
    os: str
    kernel: str
    python: str
    proc_count: int
    boot_time: str

class ProcessInfo(BaseModel):
    pid: int
    name: str
    cpu: float
    mem: float
    status: str
    username: str

class StatsResponse(BaseModel):
    cpu: CpuInfo
    memory: MemoryInfo
    disk: DiskInfo
    network: NetworkInfo
    load: LoadInfo
    system: SystemInfo
    processes: List[ProcessInfo]
    timestamp: str


# ── Routes ───────────────────────────────────────────────

@router.get("/health")
def health():
    return {"status": "ok", "time": datetime.datetime.now().isoformat()}


@router.get("/stats", response_model=StatsResponse)
def get_stats(current_user: User = Depends(require_auth)):
    now = time.time()

    # CPU
    cpu_cores = psutil.cpu_count(logical=False) or 1
    cpu_threads = psutil.cpu_count(logical=True) or 1
    per_core = psutil.cpu_percent(percpu=True, interval=0.2)
    cpu_pct = sum(per_core) / len(per_core)
    cpu_freq = psutil.cpu_freq()

    # CPU 型号（从 /proc/cpuinfo 读取，缓存避免每次读文件）
    cpu_model = "Unknown"
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if "model name" in line:
                    cpu_model = line.split(":", 1)[1].strip()
                    break
    except Exception:
        pass

    # Memory
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()

    # Disk
    disk = psutil.disk_usage("/")

    # Network
    net_now = psutil.net_io_counters()
    send_rate = recv_rate = 0.0
    last = _net_snapshot["last"]
    last_t = _net_snapshot["time"]
    if last and last_t:
        dt = now - last_t
        if dt > 0:
            send_rate = max(0, (net_now.bytes_sent - last.bytes_sent) / dt)
            recv_rate = max(0, (net_now.bytes_recv - last.bytes_recv) / dt)
    _net_snapshot["last"] = net_now
    _net_snapshot["time"] = now

    try:
        connections = len(psutil.net_connections())
    except Exception:
        connections = 0

    load1, load5, load15 = psutil.getloadavg()

    # Uptime
    uptime_secs = int(now - psutil.boot_time())
    days = uptime_secs // 86400
    hours = (uptime_secs % 86400) // 3600
    minutes = (uptime_secs % 3600) // 60
    boot_str = (
        f"运行 {days}天 {hours:02d}时{minutes:02d}分" if days > 0
        else f"运行 {hours:02d}时{minutes:02d}分"
    )

    # Processes
    procs = []
    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "status", "username"]):
        try:
            info = p.info
            procs.append(ProcessInfo(
                pid=info["pid"],
                name=(info["name"] or "unknown")[:32],
                cpu=round(info["cpu_percent"] or 0, 2),
                mem=round(info["memory_percent"] or 0, 2),
                status=info["status"] or "-",
                username=(info["username"] or "-")[:16],
            ))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    procs.sort(key=lambda x: x.cpu, reverse=True)

    return StatsResponse(
        cpu=CpuInfo(
            percent=round(cpu_pct, 1),
            percent_total=round(cpu_pct, 1),
            cores=cpu_cores,
            threads=cpu_threads,
            freq_mhz=cpu_freq.current if cpu_freq else 0,
            per_core=[round(p, 1) for p in per_core],
            model=cpu_model,
        ),
        memory=MemoryInfo(percent=mem.percent, used=mem.used, total=mem.total,
                          available=mem.available, swap_used=swap.used, swap_total=swap.total),
        disk=DiskInfo(percent=disk.percent, used=disk.used, total=disk.total, free=disk.free),
        network=NetworkInfo(bytes_sent=net_now.bytes_sent, bytes_recv=net_now.bytes_recv,
                            connections=connections, send_rate=send_rate, recv_rate=recv_rate),
        load=LoadInfo(m1=load1, m5=load5, m15=load15),
        system=SystemInfo(
            hostname=platform.node(),
            os=f"{platform.system()} {platform.release()}",
            kernel=platform.version().split("#")[0].strip(),
            python=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            proc_count=len(psutil.pids()),
            boot_time=boot_str,
        ),
        processes=procs[:15],
        timestamp=datetime.datetime.now().isoformat(),
    )
