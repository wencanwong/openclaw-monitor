<template>
  <div class="card">
    <div class="card-title">📋 Top 进程（CPU 排序）</div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>PID</th>
            <th>进程名</th>
            <th>用户</th>
            <th>CPU %</th>
            <th>内存 %</th>
            <th>状态</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in processes" :key="p.pid">
            <td class="pid">{{ p.pid }}</td>
            <td class="name">{{ p.name }}</td>
            <td class="user">{{ p.username }}</td>
            <td>
              <div class="cpu-cell">
                <span :class="colorClass(p.cpu)">{{ p.cpu.toFixed(1) }}%</span>
                <div class="mini-bar"><div class="mini-fill" :style="{ width: Math.min(p.cpu, 100) + '%' }"></div></div>
              </div>
            </td>
            <td :class="colorClass(p.mem)">{{ p.mem.toFixed(1) }}%</td>
            <td><span class="badge" :class="p.status">{{ p.status }}</span></td>
          </tr>
          <tr v-if="!processes.length">
            <td colspan="6" class="empty">加载中...</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { colorClass } from '../api.js'
defineProps({ processes: { type: Array, default: () => [] } })
</script>

<style scoped>
.card {
  background: #0f1624;
  border: 1px solid #1a3050;
  border-radius: 12px;
  padding: 20px;
  position: relative;
  overflow: hidden;
}
.card::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 2px;
  background: linear-gradient(90deg, #3b82f6, #8b5cf6);
}
.card-title {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 1.5px;
  color: #5a7fa8;
  margin-bottom: 16px;
}
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th {
  text-align: left;
  padding: 8px 10px;
  color: #5a7fa8;
  font-weight: 500;
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 1px;
  border-bottom: 1px solid #1a3050;
}
td {
  padding: 8px 10px;
  border-bottom: 1px solid #0a0e1a;
  color: #b8cceb;
  white-space: nowrap;
}
tr:last-child td { border-bottom: none; }
tr:hover td { background: #0d1220; }

.pid   { color: #5a7fa8; font-size: 12px; }
.name  { color: #d8e4f8; font-weight: 500; max-width: 180px; overflow: hidden; text-overflow: ellipsis; }
.user  { color: #7a9fc8; font-size: 12px; }

.ok   { color: #22c55e; }
.warn { color: #f59e0b; }
.crit { color: #ef4444; }

.cpu-cell { display: flex; align-items: center; gap: 8px; }
.mini-bar { width: 50px; height: 4px; background: #1a3050; border-radius: 2px; overflow: hidden; }
.mini-fill { height: 100%; background: #3b82f6; border-radius: 2px; transition: width 0.5s; }

.badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  background: #1a3050;
  color: #7a9fc8;
}
.badge.running { background: rgba(34,197,94,0.15); color: #22c55e; }
.badge.sleeping { background: rgba(59,130,246,0.1); color: #60a5fa; }
.badge.zombie { background: rgba(239,68,68,0.15); color: #ef4444; }

.empty { text-align: center; color: #5a7fa8; padding: 20px; }
</style>
