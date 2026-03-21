"""
OpenClaw Monitor v3 - 完整自动化测试套件
覆盖：API结构 / 数据范围 / 认证流程 / 限流 / 性能
"""

import pytest
from httpx import AsyncClient, ASGITransport
from main import app


@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as c:
        yield c


@pytest.fixture
async def auth_token(client):
    """获取有效 JWT Token"""
    r = await client.post("/api/auth/login", json={
        "username": "admin",
        "password": "admin123"
    })
    # 测试环境用 admin123，CI 里 init_db 会设置
    if r.status_code == 401:
        # 兼容随机密码：直接从 DB 重置
        from db.database import SessionLocal
        from models.user import User
        db = SessionLocal()
        user = db.query(User).filter(User.username == "admin").first()
        if user:
            user.set_password("admin123")
            db.commit()
        db.close()
        r = await client.post("/api/auth/login", json={
            "username": "admin", "password": "admin123"
        })
    assert r.status_code == 200
    return r.json()["access_token"]


@pytest.fixture
def auth_headers(auth_token):
    return {"Authorization": f"Bearer {auth_token}"}


# ─── /api/health ─────────────────────────────────────────

class TestHealth:
    async def test_returns_200(self, client):
        r = await client.get("/api/health")
        assert r.status_code == 200

    async def test_status_ok(self, client):
        data = (await client.get("/api/health")).json()
        assert data["status"] == "ok"

    async def test_has_timestamp(self, client):
        data = (await client.get("/api/health")).json()
        assert "time" in data and "T" in data["time"]


# ─── 认证流程 ─────────────────────────────────────────────

class TestAuth:
    async def test_login_success(self, client, auth_token):
        assert len(auth_token) > 20

    async def test_login_wrong_password(self, client):
        r = await client.post("/api/auth/login", json={
            "username": "admin", "password": "wrongpass"
        })
        assert r.status_code == 401
        assert "密码" in r.json()["detail"] or "错误" in r.json()["detail"]

    async def test_login_wrong_user(self, client):
        r = await client.post("/api/auth/login", json={
            "username": "nonexist", "password": "any"
        })
        assert r.status_code == 401

    async def test_login_response_fields(self, client, auth_token):
        r = await client.post("/api/auth/login", json={
            "username": "admin", "password": "admin123"
        })
        data = r.json()
        assert {"access_token", "token_type", "expires_in", "username", "role"}.issubset(data.keys())
        assert data["token_type"] == "bearer"
        assert data["expires_in"] > 0
        assert data["role"] == "admin"

    async def test_me_with_valid_token(self, client, auth_headers):
        r = await client.get("/api/auth/me", headers=auth_headers)
        assert r.status_code == 200
        data = r.json()
        assert data["username"] == "admin"
        assert data["role"] == "admin"

    async def test_me_without_token(self, client):
        r = await client.get("/api/auth/me")
        assert r.status_code in (401, 403)

    async def test_stats_without_token(self, client):
        r = await client.get("/api/stats")
        assert r.status_code in (401, 403)

    async def test_stats_with_invalid_token(self, client):
        r = await client.get("/api/stats", headers={"Authorization": "Bearer invalid.token.here"})
        assert r.status_code == 401

    async def test_stats_with_valid_token(self, client, auth_headers):
        r = await client.get("/api/stats", headers=auth_headers)
        assert r.status_code == 200


# ─── /api/stats 数据结构 ──────────────────────────────────

class TestStatsStructure:
    async def test_top_level_keys(self, client, auth_headers):
        data = (await client.get("/api/stats", headers=auth_headers)).json()
        required = {"cpu", "memory", "disk", "network", "load", "system", "processes", "timestamp"}
        assert required.issubset(data.keys())

    async def test_timestamp_format(self, client, auth_headers):
        data = (await client.get("/api/stats", headers=auth_headers)).json()
        assert "T" in data["timestamp"]


class TestCpuData:
    async def test_cpu_keys(self, client, auth_headers):
        cpu = (await client.get("/api/stats", headers=auth_headers)).json()["cpu"]
        assert {"percent", "percent_total", "cores", "threads", "freq_mhz", "per_core"}.issubset(cpu.keys())

    async def test_cpu_percent_range(self, client, auth_headers):
        cpu = (await client.get("/api/stats", headers=auth_headers)).json()["cpu"]
        assert 0 <= cpu["percent"] <= 100

    async def test_cpu_cores_positive(self, client, auth_headers):
        cpu = (await client.get("/api/stats", headers=auth_headers)).json()["cpu"]
        assert cpu["cores"] >= 1
        assert cpu["threads"] >= cpu["cores"]

    async def test_per_core_each_0_to_100(self, client, auth_headers):
        cpu = (await client.get("/api/stats", headers=auth_headers)).json()["cpu"]
        assert isinstance(cpu["per_core"], list) and len(cpu["per_core"]) > 0
        for i, pct in enumerate(cpu["per_core"]):
            assert 0 <= pct <= 100, f"核心 {i} 超出范围: {pct}"

    async def test_per_core_count_matches_threads(self, client, auth_headers):
        cpu = (await client.get("/api/stats", headers=auth_headers)).json()["cpu"]
        assert len(cpu["per_core"]) == cpu["threads"]

    async def test_percent_equals_average_of_per_core(self, client, auth_headers):
        cpu = (await client.get("/api/stats", headers=auth_headers)).json()["cpu"]
        avg = sum(cpu["per_core"]) / len(cpu["per_core"])
        assert abs(cpu["percent"] - round(avg, 1)) < 1.0, "总 percent 应等于 per_core 均值"


class TestMemoryData:
    async def test_memory_keys(self, client, auth_headers):
        mem = (await client.get("/api/stats", headers=auth_headers)).json()["memory"]
        assert {"percent", "used", "total", "available", "swap_used", "swap_total"}.issubset(mem.keys())

    async def test_memory_percent_range(self, client, auth_headers):
        mem = (await client.get("/api/stats", headers=auth_headers)).json()["memory"]
        assert 0 <= mem["percent"] <= 100

    async def test_used_le_total(self, client, auth_headers):
        mem = (await client.get("/api/stats", headers=auth_headers)).json()["memory"]
        assert mem["used"] <= mem["total"]

    async def test_available_le_total(self, client, auth_headers):
        mem = (await client.get("/api/stats", headers=auth_headers)).json()["memory"]
        assert mem["available"] <= mem["total"]

    async def test_swap_nonnegative(self, client, auth_headers):
        mem = (await client.get("/api/stats", headers=auth_headers)).json()["memory"]
        assert mem["swap_used"] >= 0 and mem["swap_total"] >= 0


class TestDiskData:
    async def test_disk_percent_range(self, client, auth_headers):
        disk = (await client.get("/api/stats", headers=auth_headers)).json()["disk"]
        assert 0 <= disk["percent"] <= 100

    async def test_disk_used_le_total(self, client, auth_headers):
        disk = (await client.get("/api/stats", headers=auth_headers)).json()["disk"]
        assert disk["used"] + disk["free"] <= disk["total"] + 1_048_576


class TestNetworkData:
    async def test_network_keys(self, client, auth_headers):
        net = (await client.get("/api/stats", headers=auth_headers)).json()["network"]
        assert {"bytes_sent", "bytes_recv", "connections", "send_rate", "recv_rate"}.issubset(net.keys())

    async def test_rates_nonnegative(self, client, auth_headers):
        net = (await client.get("/api/stats", headers=auth_headers)).json()["network"]
        assert net["send_rate"] >= 0 and net["recv_rate"] >= 0


class TestProcessData:
    async def test_processes_sorted_by_cpu(self, client, auth_headers):
        procs = (await client.get("/api/stats", headers=auth_headers)).json()["processes"]
        cpus = [p["cpu"] for p in procs]
        assert cpus == sorted(cpus, reverse=True), "进程未按 CPU 降序"

    async def test_processes_max_15(self, client, auth_headers):
        procs = (await client.get("/api/stats", headers=auth_headers)).json()["processes"]
        assert len(procs) <= 15

    async def test_process_all_fields(self, client, auth_headers):
        procs = (await client.get("/api/stats", headers=auth_headers)).json()["processes"]
        for p in procs:
            assert {"pid", "name", "cpu", "mem", "status", "username"}.issubset(p.keys())
            assert p["pid"] > 0
            assert 0 <= p["cpu"]
            assert 0 <= p["mem"] <= 100


# ─── 性能测试 ─────────────────────────────────────────────

class TestPerformance:
    async def test_stats_under_3s(self, client, auth_headers):
        import time
        t = time.time()
        await client.get("/api/stats", headers=auth_headers)
        assert time.time() - t < 3.0

    async def test_health_under_1s(self, client):
        import time
        t = time.time()
        await client.get("/api/health")
        assert time.time() - t < 1.0

    async def test_stable_values(self, client, auth_headers):
        """多次请求，不变字段应保持一致"""
        d1 = (await client.get("/api/stats", headers=auth_headers)).json()
        d2 = (await client.get("/api/stats", headers=auth_headers)).json()
        assert d1["memory"]["total"] == d2["memory"]["total"]
        assert d1["cpu"]["cores"] == d2["cpu"]["cores"]
        assert d1["disk"]["total"] == d2["disk"]["total"]


# ─── 错误处理 ─────────────────────────────────────────────

class TestErrorHandling:
    async def test_404(self, client):
        assert (await client.get("/api/nonexistent")).status_code == 404

    async def test_method_not_allowed(self, client):
        assert (await client.post("/api/stats")).status_code in (403, 405)

    async def test_empty_login_body(self, client):
        r = await client.post("/api/auth/login", json={})
        assert r.status_code == 422  # FastAPI validation error
