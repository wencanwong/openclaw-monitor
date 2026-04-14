"""
后台采集器 - 每 60 秒采集一次系统指标，写入历史表并评估告警规则。
"""
import asyncio
import json
import time
from datetime import datetime, timedelta

import httpx
import psutil

from db.database import SessionLocal
from models.metrics import MetricSnapshot
from models.alert import AlertRule, AlertEvent

# ── 网络速率快照（采集器内部使用）──────────────────────────
_net_snapshot: dict = {"last": None, "time": None}

# ── 规则连续触发次数（rule_id -> count）──────────────────
_breach_count: dict[int, int] = {}

_OP_STR = {"gt": ">", "gte": "≥", "lt": "<", "lte": "≤"}
_METRIC_LABEL = {
    "cpu": "CPU", "memory": "内存", "disk": "磁盘",
    "net_send": "发送速率", "net_recv": "接收速率",
    "load1": "1分钟负载",
}


# ── 采集 ──────────────────────────────────────────────────

def _collect() -> dict:
    now = time.time()

    per_core = psutil.cpu_percent(percpu=True, interval=0.2)
    cpu = round(sum(per_core) / len(per_core), 1)

    mem  = psutil.virtual_memory()
    disk = psutil.disk_usage("/")

    net_now = psutil.net_io_counters()
    send_rate = recv_rate = 0.0
    last = _net_snapshot["last"]
    last_t = _net_snapshot["time"]
    if last and last_t:
        dt = now - last_t
        if dt > 0:
            send_rate = max(0.0, (net_now.bytes_sent - last.bytes_sent) / dt)
            recv_rate = max(0.0, (net_now.bytes_recv - last.bytes_recv) / dt)
    _net_snapshot["last"] = net_now
    _net_snapshot["time"] = now

    load1, load5, load15 = psutil.getloadavg()

    return {
        "cpu": cpu,
        "memory": round(mem.percent, 1),
        "disk": round(disk.percent, 1),
        "net_send": round(send_rate, 0),
        "net_recv": round(recv_rate, 0),
        "load1": round(load1, 2),
        "load5": round(load5, 2),
        "load15": round(load15, 2),
    }


# ── 规则评估 ─────────────────────────────────────────────

def _eval_condition(value: float, operator: str, threshold: float) -> bool:
    if operator == "gt":  return value > threshold
    if operator == "gte": return value >= threshold
    if operator == "lt":  return value < threshold
    if operator == "lte": return value <= threshold
    return False


def _evaluate_rules(metrics: dict, db) -> list[AlertEvent]:
    """返回新触发的告警事件列表"""
    new_events: list[AlertEvent] = []
    rules: list[AlertRule] = db.query(AlertRule).filter(AlertRule.enabled == True).all()

    triggered_rule_ids: set[int] = set()

    for rule in rules:
        value = metrics.get(rule.metric)
        if value is None:
            continue

        breached = _eval_condition(value, rule.operator, rule.threshold)

        if breached:
            triggered_rule_ids.add(rule.id)
            _breach_count[rule.id] = _breach_count.get(rule.id, 0) + 1
            # 连续触发时长（秒）估算 = count × 60
            breach_duration = _breach_count[rule.id] * 60

            if breach_duration >= rule.duration_s:
                # 检查是否已有 active 事件
                active = db.query(AlertEvent).filter(
                    AlertEvent.rule_id == rule.id,
                    AlertEvent.status == "active",
                ).first()
                if not active:
                    label = _METRIC_LABEL.get(rule.metric, rule.metric)
                    op_str = _OP_STR.get(rule.operator, rule.operator)
                    event = AlertEvent(
                        rule_id=rule.id,
                        rule_name=rule.name,
                        metric=rule.metric,
                        threshold=rule.threshold,
                        value=value,
                        message=f"{rule.name}: {label} {op_str} {rule.threshold}（当前 {value}）",
                        status="active",
                    )
                    db.add(event)
                    db.flush()
                    new_events.append(event)
        else:
            _breach_count.pop(rule.id, None)
            # 自动恢复
            active = db.query(AlertEvent).filter(
                AlertEvent.rule_id == rule.id,
                AlertEvent.status == "active",
            ).first()
            if active:
                active.status = "resolved"
                active.resolved_at = datetime.utcnow()

    # 规则被删除 / 禁用后，清理无对应规则的计数
    valid_ids = {r.id for r in rules}
    stale = [k for k in _breach_count if k not in valid_ids]
    for k in stale:
        del _breach_count[k]

    db.commit()
    return new_events


# ── 通知发送 ─────────────────────────────────────────────

async def _send_notifications(events: list[AlertEvent], db) -> None:
    if not events:
        return
    from models.notify import NotifyChannel
    channels: list[NotifyChannel] = (
        db.query(NotifyChannel).filter(NotifyChannel.enabled == True).all()
    )
    if not channels:
        return

    for event in events:
        for channel in channels:
            try:
                cfg: dict = json.loads(channel.config_json or "{}")
                if channel.type == "webhook":
                    url = cfg.get("url", "").strip()
                    if not url:
                        continue
                    body = cfg.get("body_template", "").strip()
                    if not body:
                        body = json.dumps({
                            "msgtype": "text",
                            "text": {"content": f"[OpenClaw 告警]\n{event.message}"},
                        }, ensure_ascii=False)
                    else:
                        body = body.replace("{{message}}", event.message)
                    async with httpx.AsyncClient(timeout=10) as client:
                        await client.post(
                            url,
                            content=body,
                            headers={"Content-Type": "application/json"},
                        )
                elif channel.type == "email":
                    # 邮件通过 smtplib 同步发送（放到线程池）
                    import asyncio
                    await asyncio.get_event_loop().run_in_executor(
                        None, _send_email, cfg, event.message
                    )
            except Exception as exc:
                print(f"[notifier] channel={channel.name} error: {exc}")


def _send_email(cfg: dict, message: str) -> None:
    import smtplib
    from email.mime.text import MIMEText

    host    = cfg.get("smtp_host", "")
    port    = int(cfg.get("smtp_port", 465))
    user    = cfg.get("smtp_user", "")
    passwd  = cfg.get("smtp_pass", "")
    to_addr = cfg.get("to", "")
    if not (host and user and passwd and to_addr):
        return

    msg = MIMEText(message, "plain", "utf-8")
    msg["Subject"] = "[OpenClaw Monitor] 告警通知"
    msg["From"]    = user
    msg["To"]      = to_addr

    with smtplib.SMTP_SSL(host, port) as smtp:
        smtp.login(user, passwd)
        smtp.sendmail(user, [to_addr], msg.as_string())


# ── 主循环 ────────────────────────────────────────────────

COLLECT_INTERVAL = 60   # 秒
RETAIN_DAYS      = 7    # 保留天数


async def collector_loop() -> None:
    """FastAPI lifespan 中 create_task 启动此协程。"""
    print("[collector] 后台采集器启动，间隔 60 秒")
    while True:
        try:
            metrics = _collect()
            db = SessionLocal()
            try:
                # 存储快照
                db.add(MetricSnapshot(
                    cpu      = metrics["cpu"],
                    memory   = metrics["memory"],
                    disk     = metrics["disk"],
                    net_send = metrics["net_send"],
                    net_recv = metrics["net_recv"],
                    load1    = metrics["load1"],
                    load5    = metrics["load5"],
                    load15   = metrics["load15"],
                ))
                db.commit()

                # 评估告警规则
                new_events = _evaluate_rules(metrics, db)

                # 清理过期快照
                cutoff = datetime.utcnow() - timedelta(days=RETAIN_DAYS)
                db.query(MetricSnapshot).filter(MetricSnapshot.ts < cutoff).delete()
                db.commit()

                # 发送通知（异步，不阻塞采集）
                if new_events:
                    await _send_notifications(new_events, db)

            finally:
                db.close()
        except Exception as exc:
            print(f"[collector] error: {exc}")

        await asyncio.sleep(COLLECT_INTERVAL)
