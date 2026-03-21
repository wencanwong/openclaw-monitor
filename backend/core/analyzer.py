"""
智能性能分析引擎
- 规则引擎：实时告警（无需 AI）
- 趋势分析：基于历史数据检测上升/下降趋势
- AI 诊断：调用 LLM 生成深度分析报告（可选）
"""

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Literal

# ── 历史数据缓存（最近 60 个采样点，约 1 分钟）──────────────
MAX_HISTORY = 60
_history: deque = deque(maxlen=MAX_HISTORY)


@dataclass
class Issue:
    level: Literal["info", "warning", "critical"]
    category: str        # cpu / memory / disk / network / process
    title: str
    detail: str
    suggestion: str
    value: float = 0.0


@dataclass
class AnalysisResult:
    issues: list = field(default_factory=list)
    score: int = 100          # 健康分 0-100
    summary: str = ""
    trend: dict = field(default_factory=dict)   # 各指标趋势
    ai_report: str = ""       # AI 深度报告（可选）
    timestamp: float = field(default_factory=time.time)


def push_snapshot(stats: dict):
    """推入一条历史快照"""
    _history.append({
        "ts": time.time(),
        "cpu": stats["cpu"]["percent"],
        "mem": stats["memory"]["percent"],
        "disk": stats["disk"]["percent"],
        "net_send": stats["network"]["send_rate"],
        "net_recv": stats["network"]["recv_rate"],
    })


def _trend(key: str, window: int = 10) -> str:
    """计算最近 window 个点的趋势"""
    if len(_history) < 3:
        return "stable"
    samples = [s[key] for s in list(_history)[-window:]]
    if len(samples) < 3:
        return "stable"
    first_half = sum(samples[:len(samples)//2]) / (len(samples)//2)
    second_half = sum(samples[len(samples)//2:]) / (len(samples) - len(samples)//2)
    delta = second_half - first_half
    if delta > 5:   return "rising"
    if delta < -5:  return "falling"
    return "stable"


def _sustained_high(key: str, threshold: float, window: int = 10) -> bool:
    """判断指标是否持续高位（连续 window 个点超过阈值）"""
    if len(_history) < window:
        return False
    return all(s[key] >= threshold for s in list(_history)[-window:])


def analyze(stats: dict) -> AnalysisResult:
    """主分析函数：输入当前 stats，输出分析结果"""
    push_snapshot(stats)

    issues = []
    score = 100
    cpu = stats["cpu"]
    mem = stats["memory"]
    disk = stats["disk"]
    net = stats["network"]
    procs = stats["processes"]

    # ── CPU 分析 ─────────────────────────────────────────
    if cpu["percent"] >= 95:
        issues.append(Issue("critical", "cpu", "CPU 严重过载",
            f"CPU 使用率 {cpu['percent']}%，系统响应将严重下降",
            "立即排查高负载进程，考虑扩容或迁移服务", cpu["percent"]))
        score -= 30
    elif cpu["percent"] >= 80:
        issues.append(Issue("warning", "cpu", "CPU 使用率偏高",
            f"CPU 使用率 {cpu['percent']}%，超过安全阈值 80%",
            "检查是否有异常进程占用，评估是否需要扩容", cpu["percent"]))
        score -= 15

    # 持续高 CPU（超过 10 个采样点 >= 70%）
    if _sustained_high("cpu", 70):
        issues.append(Issue("warning", "cpu", "CPU 持续高负载",
            "过去约 10 秒 CPU 持续超过 70%，非瞬时峰值",
            "建议检查定时任务、循环进程或内存泄漏导致的 swap", cpu["percent"]))
        score -= 10

    # 单核满载
    hot_cores = [i for i, p in enumerate(cpu["per_core"]) if p >= 90]
    if hot_cores:
        issues.append(Issue("warning", "cpu", f"核心 C{hot_cores[0]} 接近满载",
            f"核心 {hot_cores} 使用率 ≥90%，可能存在单线程瓶颈",
            "检查是否有单线程密集型任务，考虑多线程优化", cpu["per_core"][hot_cores[0]]))
        score -= 8

    # ── 内存分析 ──────────────────────────────────────────
    if mem["percent"] >= 90:
        issues.append(Issue("critical", "memory", "内存即将耗尽",
            f"内存使用率 {mem['percent']}%，可用内存仅 {mem['available']//1024//1024} MB",
            "立即释放内存或重启高占用服务，防止 OOM Killer 触发", mem["percent"]))
        score -= 25
    elif mem["percent"] >= 75:
        issues.append(Issue("warning", "memory", "内存使用偏高",
            f"内存使用率 {mem['percent']}%",
            "监控内存增长趋势，排查是否存在内存泄漏", mem["percent"]))
        score -= 12

    if mem["swap_total"] > 0:
        swap_pct = mem["swap_used"] / mem["swap_total"] * 100
        if swap_pct >= 50:
            issues.append(Issue("warning", "memory", "Swap 使用过高",
                f"Swap 使用率 {swap_pct:.1f}%，说明物理内存不足",
                "增加物理内存，或减少内存密集型服务", swap_pct))
            score -= 10

    # ── 磁盘分析 ──────────────────────────────────────────
    if disk["percent"] >= 95:
        issues.append(Issue("critical", "disk", "磁盘空间严重不足",
            f"磁盘使用率 {disk['percent']}%，剩余仅 {disk['free']//1024//1024//1024} GB",
            "立即清理日志、临时文件或扩展磁盘", disk["percent"]))
        score -= 25
    elif disk["percent"] >= 80:
        issues.append(Issue("warning", "disk", "磁盘空间不足",
            f"磁盘使用率 {disk['percent']}%",
            "清理不必要文件，设置日志轮转策略", disk["percent"]))
        score -= 10

    # ── 网络分析 ──────────────────────────────────────────
    if net["send_rate"] > 100 * 1024 * 1024:   # > 100 MB/s
        issues.append(Issue("warning", "network", "出站流量异常高",
            f"发送速率 {net['send_rate']/1024/1024:.1f} MB/s",
            "检查是否有数据传输任务或异常外发流量", net["send_rate"]))
        score -= 8
    if net["recv_rate"] > 100 * 1024 * 1024:
        issues.append(Issue("warning", "network", "入站流量异常高",
            f"接收速率 {net['recv_rate']/1024/1024:.1f} MB/s",
            "检查是否有大量请求涌入或下载任务", net["recv_rate"]))
        score -= 8

    # ── 进程分析 ──────────────────────────────────────────
    zombie_procs = [p for p in procs if p.get("status") == "zombie"]
    if zombie_procs:
        issues.append(Issue("warning", "process", f"发现 {len(zombie_procs)} 个僵尸进程",
            f"进程: {[p['name'] for p in zombie_procs[:3]]}",
            "检查父进程是否正常回收子进程", 0))
        score -= 5

    top_cpu_proc = procs[0] if procs else None
    if top_cpu_proc and top_cpu_proc.get("cpu", 0) >= 50:
        issues.append(Issue("warning", "process", "单进程 CPU 占用过高",
            f"进程 '{top_cpu_proc['name']}' (PID {top_cpu_proc['pid']}) 占用 {top_cpu_proc['cpu']}% CPU",
            "确认该进程是否正常，必要时重启或 kill", top_cpu_proc["cpu"]))
        score -= 8

    # ── 趋势 ──────────────────────────────────────────────
    trend = {
        "cpu":  _trend("cpu"),
        "mem":  _trend("mem"),
        "disk": _trend("disk"),
    }

    # ── 健康分 clamp ──────────────────────────────────────
    score = max(0, min(100, score))

    # ── 摘要 ──────────────────────────────────────────────
    if score >= 90:
        summary = "✅ 系统运行健康，各项指标正常"
    elif score >= 70:
        summary = "⚠️ 系统存在轻微异常，建议关注"
    elif score >= 50:
        summary = "🚨 系统存在明显性能问题，需要处理"
    else:
        summary = "🔴 系统状态危险，请立即介入！"

    return AnalysisResult(
        issues=issues,
        score=score,
        summary=summary,
        trend=trend,
    )


async def ai_analyze(stats: dict, issues: list) -> str:
    """
    调用 Claude 进行深度 AI 分析（异步）
    返回自然语言报告
    """
    try:
        import anthropic
        import json

        issues_text = "\n".join([
            f"- [{i.level.upper()}] {i.title}: {i.detail}"
            for i in issues
        ]) or "暂无告警"

        prompt = f"""你是一名专业的 Linux 服务器性能分析专家。
以下是当前服务器的实时监控数据，请给出简洁的性能诊断报告（中文，200字以内）：

**系统指标：**
- CPU: {stats['cpu']['percent']}%（{stats['cpu']['cores']}核 {stats['cpu']['model']}）
- 内存: {stats['memory']['percent']}%（已用 {stats['memory']['used']//1024//1024} MB / 共 {stats['memory']['total']//1024//1024} MB）
- 磁盘: {stats['disk']['percent']}%
- 负载: {stats['load']['m1']:.2f} / {stats['load']['m5']:.2f} / {stats['load']['m15']:.2f}
- 进程数: {stats['system']['proc_count']}

**当前告警：**
{issues_text}

请分析：1) 主要瓶颈在哪？2) 根本原因判断 3) 最重要的一条优化建议"""

        client = anthropic.Anthropic()
        message = client.messages.create(
            model="claude-3-5-haiku-20241022",
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}]
        )
        return message.content[0].text

    except ImportError:
        return "（AI 分析需要安装 anthropic 库：pip install anthropic）"
    except Exception as e:
        return f"（AI 分析暂时不可用：{str(e)[:50]}）"
