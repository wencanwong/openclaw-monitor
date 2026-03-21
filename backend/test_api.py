"""
OpenClaw Monitor v2 - 自动化测试套件
测试所有 API 接口的正确性、数据完整性、边界情况
"""

import pytest
from httpx import AsyncClient, ASGITransport
from main import app


# ─── Fixtures ────────────────────────────────────────────

@pytest.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as c:
        yield c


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
        assert "time" in data
        assert len(data["time"]) > 0


# ─── /api/stats ──────────────────────────────────────────

class TestStatsStructure:
    """验证响应结构完整性"""

    async def test_returns_200(self, client):
        r = await client.get("/api/stats")
        assert r.status_code == 200

    async def test_content_type_json(self, client):
        r = await client.get("/api/stats")
        assert "application/json" in r.headers["content-type"]

    async def test_top_level_keys(self, client):
        data = (await client.get("/api/stats")).json()
        required = {"cpu", "memory", "disk", "network", "load", "system", "processes", "timestamp"}
        assert required.issubset(data.keys()), f"缺少字段: {required - data.keys()}"

    async def test_has_timestamp(self, client):
        data = (await client.get("/api/stats")).json()
        assert "timestamp" in data
        assert "T" in data["timestamp"]  # ISO格式


class TestCpuData:
    """CPU 数据验证"""

    async def test_cpu_keys(self, client):
        cpu = (await client.get("/api/stats")).json()["cpu"]
        assert {"percent", "cores", "threads", "freq_mhz", "per_core"}.issubset(cpu.keys())

    async def test_cpu_percent_range(self, client):
        cpu = (await client.get("/api/stats")).json()["cpu"]
        assert 0 <= cpu["percent"] <= 100, f"CPU% 超出范围: {cpu['percent']}"

    async def test_cpu_cores_positive(self, client):
        cpu = (await client.get("/api/stats")).json()["cpu"]
        assert cpu["cores"] >= 1, "核心数应 >= 1"
        assert cpu["threads"] >= cpu["cores"], "线程数应 >= 核心数"

    async def test_per_core_list(self, client):
        cpu = (await client.get("/api/stats")).json()["cpu"]
        assert isinstance(cpu["per_core"], list), "per_core 应为列表"
        assert len(cpu["per_core"]) > 0, "per_core 不应为空"

    async def test_per_core_values_range(self, client):
        cpu = (await client.get("/api/stats")).json()["cpu"]
        for i, pct in enumerate(cpu["per_core"]):
            assert 0 <= pct <= 100, f"核心{i} CPU% 超出范围: {pct}"

    async def test_freq_nonnegative(self, client):
        cpu = (await client.get("/api/stats")).json()["cpu"]
        assert cpu["freq_mhz"] >= 0, f"频率应 >= 0，实际: {cpu['freq_mhz']}"


class TestMemoryData:
    """内存数据验证"""

    async def test_memory_keys(self, client):
        mem = (await client.get("/api/stats")).json()["memory"]
        assert {"percent", "used", "total", "available", "swap_used", "swap_total"}.issubset(mem.keys())

    async def test_memory_percent_range(self, client):
        mem = (await client.get("/api/stats")).json()["memory"]
        assert 0 <= mem["percent"] <= 100

    async def test_used_le_total(self, client):
        mem = (await client.get("/api/stats")).json()["memory"]
        assert mem["used"] <= mem["total"], f"used({mem['used']}) > total({mem['total']})"

    async def test_available_le_total(self, client):
        mem = (await client.get("/api/stats")).json()["memory"]
        assert mem["available"] <= mem["total"]

    async def test_total_positive(self, client):
        mem = (await client.get("/api/stats")).json()["memory"]
        assert mem["total"] > 0, "内存总量应 > 0"

    async def test_swap_nonnegative(self, client):
        mem = (await client.get("/api/stats")).json()["memory"]
        assert mem["swap_used"] >= 0
        assert mem["swap_total"] >= 0


class TestDiskData:
    """磁盘数据验证"""

    async def test_disk_keys(self, client):
        disk = (await client.get("/api/stats")).json()["disk"]
        assert {"percent", "used", "total", "free"}.issubset(disk.keys())

    async def test_disk_percent_range(self, client):
        disk = (await client.get("/api/stats")).json()["disk"]
        assert 0 <= disk["percent"] <= 100

    async def test_used_plus_free_le_total(self, client):
        disk = (await client.get("/api/stats")).json()["disk"]
        # 允许 1MB 误差（文件系统保留块）
        assert disk["used"] + disk["free"] <= disk["total"] + 1_048_576

    async def test_total_positive(self, client):
        disk = (await client.get("/api/stats")).json()["disk"]
        assert disk["total"] > 0


class TestNetworkData:
    """网络数据验证"""

    async def test_network_keys(self, client):
        net = (await client.get("/api/stats")).json()["network"]
        assert {"bytes_sent", "bytes_recv", "connections", "send_rate", "recv_rate"}.issubset(net.keys())

    async def test_bytes_nonnegative(self, client):
        net = (await client.get("/api/stats")).json()["network"]
        assert net["bytes_sent"] >= 0
        assert net["bytes_recv"] >= 0

    async def test_connections_nonnegative(self, client):
        net = (await client.get("/api/stats")).json()["network"]
        assert net["connections"] >= 0

    async def test_rates_nonnegative(self, client):
        net = (await client.get("/api/stats")).json()["network"]
        assert net["send_rate"] >= 0
        assert net["recv_rate"] >= 0


class TestLoadData:
    """系统负载验证"""

    async def test_load_keys(self, client):
        load = (await client.get("/api/stats")).json()["load"]
        assert {"m1", "m5", "m15"}.issubset(load.keys())

    async def test_load_nonnegative(self, client):
        load = (await client.get("/api/stats")).json()["load"]
        assert load["m1"] >= 0
        assert load["m5"] >= 0
        assert load["m15"] >= 0

    async def test_load_reasonable(self, client):
        """负载不应异常高（超过核心数100倍视为异常）"""
        data = (await client.get("/api/stats")).json()
        cores = data["cpu"]["cores"]
        load = data["load"]
        assert load["m1"] < cores * 100, f"1分钟负载异常: {load['m1']}"


class TestSystemData:
    """系统信息验证"""

    async def test_system_keys(self, client):
        sys_info = (await client.get("/api/stats")).json()["system"]
        assert {"hostname", "os", "kernel", "python", "proc_count", "boot_time"}.issubset(sys_info.keys())

    async def test_hostname_nonempty(self, client):
        sys_info = (await client.get("/api/stats")).json()["system"]
        assert sys_info["hostname"].strip() != "", "主机名不应为空"

    async def test_proc_count_positive(self, client):
        sys_info = (await client.get("/api/stats")).json()["system"]
        assert sys_info["proc_count"] > 0, f"进程数应 > 0，实际: {sys_info['proc_count']}"

    async def test_python_version_format(self, client):
        sys_info = (await client.get("/api/stats")).json()["system"]
        parts = sys_info["python"].split(".")
        assert len(parts) == 3, f"Python 版本格式错误: {sys_info['python']}"
        assert all(p.isdigit() for p in parts)

    async def test_boot_time_nonempty(self, client):
        sys_info = (await client.get("/api/stats")).json()["system"]
        assert sys_info["boot_time"] != ""


class TestProcessData:
    """进程数据验证"""

    async def test_processes_is_list(self, client):
        procs = (await client.get("/api/stats")).json()["processes"]
        assert isinstance(procs, list)

    async def test_processes_nonempty(self, client):
        procs = (await client.get("/api/stats")).json()["processes"]
        assert len(procs) > 0, "进程列表不应为空"

    async def test_processes_max_15(self, client):
        procs = (await client.get("/api/stats")).json()["processes"]
        assert len(procs) <= 15, f"进程数超过15: {len(procs)}"

    async def test_process_keys(self, client):
        procs = (await client.get("/api/stats")).json()["processes"]
        required = {"pid", "name", "cpu", "mem", "status", "username"}
        for p in procs:
            assert required.issubset(p.keys()), f"进程缺少字段: {required - p.keys()}"

    async def test_process_pid_positive(self, client):
        procs = (await client.get("/api/stats")).json()["processes"]
        for p in procs:
            assert p["pid"] > 0, f"PID 应 > 0: {p['pid']}"

    async def test_process_cpu_range(self, client):
        procs = (await client.get("/api/stats")).json()["processes"]
        for p in procs:
            assert p["cpu"] >= 0, f"进程 {p['name']} CPU% 为负: {p['cpu']}"

    async def test_process_mem_range(self, client):
        procs = (await client.get("/api/stats")).json()["processes"]
        for p in procs:
            assert 0 <= p["mem"] <= 100, f"进程 {p['name']} 内存% 超出范围: {p['mem']}"

    async def test_processes_sorted_by_cpu(self, client):
        """进程应按 CPU 降序排列"""
        procs = (await client.get("/api/stats")).json()["processes"]
        cpus = [p["cpu"] for p in procs]
        assert cpus == sorted(cpus, reverse=True), "进程未按 CPU 降序排列"

    async def test_process_name_nonempty(self, client):
        procs = (await client.get("/api/stats")).json()["processes"]
        for p in procs:
            assert p["name"].strip() != "", f"进程名为空 (PID: {p['pid']})"


# ─── 性能测试 ─────────────────────────────────────────────

class TestPerformance:
    async def test_stats_response_time(self, client):
        """API 应在 3 秒内响应"""
        import time
        start = time.time()
        await client.get("/api/stats")
        elapsed = time.time() - start
        assert elapsed < 3.0, f"响应过慢: {elapsed:.2f}s"

    async def test_health_response_time(self, client):
        import time
        start = time.time()
        await client.get("/api/health")
        elapsed = time.time() - start
        assert elapsed < 1.0, f"健康检查过慢: {elapsed:.2f}s"

    async def test_consecutive_calls_consistent(self, client):
        """连续两次调用结果应一致（总内存不变）"""
        d1 = (await client.get("/api/stats")).json()
        d2 = (await client.get("/api/stats")).json()
        assert d1["memory"]["total"] == d2["memory"]["total"], "总内存不应改变"
        assert d1["disk"]["total"] == d2["disk"]["total"], "磁盘总量不应改变"
        assert d1["cpu"]["cores"] == d2["cpu"]["cores"], "CPU 核心数不应改变"


# ─── 404 / 错误处理 ───────────────────────────────────────

class TestErrorHandling:
    async def test_unknown_route_404(self, client):
        r = await client.get("/api/nonexistent")
        assert r.status_code == 404

    async def test_wrong_method(self, client):
        r = await client.post("/api/stats")
        assert r.status_code == 405
