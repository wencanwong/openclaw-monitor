<template>
  <div class="app">
    <!-- 未登录 → 显示登录页 -->
    <LoginPage v-if="!loggedIn" @logged-in="onLoggedIn" />

    <!-- 已登录 → 显示监控面板 -->
    <template v-else>
    <!-- Header -->
    <header class="header">
      <div class="header-left">
        <span class="logo">🦞</span>
        <div>
          <h1>OpenClaw Monitor</h1>
          <p class="version">v3.0 · 智能运维</p>
        </div>
        <div class="status-dot" :class="{ error: hasError }"></div>
        <span class="status-text" :class="{ 'status-err': hasError }">
          {{ hasError ? '连接失败' : '实时监控' }}
        </span>
      </div>
      <div class="header-right">
        <span class="refresh-info" v-if="currentPage === 'dashboard'">🔄 {{ refreshInterval }}s 刷新</span>
        <!-- 告警徽章 -->
        <button
          :class="['alert-badge-btn', { 'has-alert': alertCount > 0 }]"
          @click="currentPage = 'alerts'"
          title="查看告警"
        >
          🔔 <span v-if="alertCount > 0" class="alert-count">{{ alertCount }}</span>
        </button>
        <span class="user-badge">👤 {{ currentUser }}</span>
        <button class="btn-logout" @click="handleLogout">退出</button>
        <span class="clock">{{ clock }}</span>
      </div>
    </header>

    <!-- 导航 -->
    <nav class="nav">
      <button
        v-for="page in pages" :key="page.key"
        :class="['nav-btn', { active: currentPage === page.key }]"
        @click="currentPage = page.key"
      >
        {{ page.icon }} {{ page.label }}
      </button>
    </nav>

    <!-- Main -->
    <main class="main">

      <!-- 仪表板 -->
      <template v-if="currentPage === 'dashboard'">
        <!-- Row 1: 核心指标 -->
        <div class="row-grid four-col">
          <MetricCard
            icon="⚡" title="CPU 使用率"
            :value="stats ? stats.cpu.percent.toFixed(1) + '%' : '--'"
            :sub="stats ? stats.cpu.model : ''"
            :value-class="stats ? colorClass(stats.cpu.percent) : 'default'"
            :show-bar="true"
            :pct="stats ? stats.cpu.percent : 0"
            bar-class="blue"
          />
          <MetricCard
            icon="🧠" title="内存"
            :value="stats ? stats.memory.percent.toFixed(1) + '%' : '--'"
            :sub="stats ? fmtBytes(stats.memory.used) + ' / ' + fmtBytes(stats.memory.total) : ''"
            :value-class="stats ? colorClass(stats.memory.percent) : 'default'"
            :show-bar="true"
            :pct="stats ? stats.memory.percent : 0"
            bar-class="purple"
          />
          <MetricCard
            icon="💾" title="磁盘 /"
            :value="stats ? stats.disk.percent.toFixed(1) + '%' : '--'"
            :sub="stats ? fmtBytes(stats.disk.used) + ' / ' + fmtBytes(stats.disk.total) : ''"
            :value-class="stats ? colorClass(stats.disk.percent) : 'default'"
            :show-bar="true"
            :pct="stats ? stats.disk.percent : 0"
            bar-class="amber"
          />
          <MetricCard
            icon="⏱️" title="运行时间"
            :value="stats ? stats.system.boot_time.replace('运行 ', '') : '--'"
            :sub="stats ? '进程数 ' + stats.system.proc_count : ''"
            value-class="default"
          />
        </div>

        <!-- Row 2: 每核 + 网络 + 系统信息 -->
        <div class="row-grid three-col">
          <CpuCoresCard :per-core="stats ? stats.cpu.per_core : []" />
          <NetworkCard :network="stats ? stats.network : null" />
          <SysInfoCard
            :system="stats ? stats.system : null"
            :load="stats ? stats.load : null"
            :cpu-cores="stats ? stats.cpu.cores : 1"
          />
        </div>

        <!-- Row 3: 进程表 -->
        <div class="row-grid one-col">
          <ProcessTable :processes="stats ? stats.processes : []" />
        </div>
      </template>

      <!-- 历史趋势 -->
      <template v-else-if="currentPage === 'history'">
        <HistoryPage />
      </template>

      <!-- 告警管理 -->
      <template v-else-if="currentPage === 'alerts'">
        <AlertsPage ref="alertsPageRef" @alert-count="alertCount = $event" />
      </template>

      <!-- 通知设置 -->
      <template v-else-if="currentPage === 'settings'">
        <SettingsPage />
      </template>

    </main>

    <footer class="footer">
      OpenClaw Monitor v3.0 · 前端: Vue 3 + Vite · 后端: FastAPI + psutil
      <span v-if="lastUpdate && currentPage === 'dashboard'"> · 上次更新: {{ lastUpdate }}</span>
    </footer>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch } from 'vue'
import MetricCard    from './components/MetricCard.vue'
import ProcessTable  from './components/ProcessTable.vue'
import NetworkCard   from './components/NetworkCard.vue'
import SysInfoCard   from './components/SysInfoCard.vue'
import CpuCoresCard  from './components/CpuCoresCard.vue'
import LoginPage     from './components/LoginPage.vue'
import HistoryPage   from './components/HistoryPage.vue'
import AlertsPage    from './components/AlertsPage.vue'
import SettingsPage  from './components/SettingsPage.vue'
import {
  fetchStats, fmtBytes, colorClass,
  isLoggedIn, getUser, clearAuth, logout,
  fetchActiveAlertCount,
} from './api.js'

const pages = [
  { key: 'dashboard', icon: '📊', label: '仪表板' },
  { key: 'history',   icon: '📈', label: '历史趋势' },
  { key: 'alerts',    icon: '🔔', label: '告警管理' },
  { key: 'settings',  icon: '⚙️',  label: '通知设置' },
]

const loggedIn    = ref(isLoggedIn())
const currentUser = ref(getUser() || '')
const currentPage = ref('dashboard')
const stats       = ref(null)
const hasError    = ref(false)
const clock       = ref('')
const lastUpdate  = ref('')
const alertCount  = ref(0)
const alertsPageRef = ref(null)
const refreshInterval = 1

let timer = null
let clockTimer = null
let alertTimer = null

function onLoggedIn(username) {
  loggedIn.value = true
  currentUser.value = username
  startPolling()
  loadAlertCount()
}

async function handleLogout() {
  await logout()
  loggedIn.value = false
  currentUser.value = ''
  stats.value = null
  stopPolling()
}

function updateClock() {
  clock.value = new Date().toLocaleTimeString('zh-CN')
}

async function refresh() {
  try {
    stats.value = await fetchStats()
    hasError.value = false
    lastUpdate.value = new Date().toLocaleTimeString('zh-CN')
  } catch (e) {
    if (e.message.includes('未授权')) loggedIn.value = false
    hasError.value = true
  }
}

async function loadAlertCount() {
  try {
    const r = await fetchActiveAlertCount()
    alertCount.value = r.active || 0
  } catch {}
}

function startPolling() {
  refresh()
  timer = setInterval(refresh, refreshInterval * 1000)
  alertTimer = setInterval(loadAlertCount, 30_000)
}

function stopPolling() {
  clearInterval(timer); timer = null
  clearInterval(alertTimer); alertTimer = null
}

window.addEventListener('auth:logout', () => {
  loggedIn.value = false
  stopPolling()
})

onMounted(() => {
  updateClock()
  clockTimer = setInterval(updateClock, 1000)
  if (loggedIn.value) {
    startPolling()
    loadAlertCount()
  }
})

onUnmounted(() => {
  stopPolling()
  clearInterval(clockTimer)
})
</script>

<style scoped>
.app { display: flex; flex-direction: column; min-height: 100vh; }

/* Header */
.header {
  background: #0d1424;
  border-bottom: 1px solid #1a3050;
  padding: 16px 28px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  position: sticky;
  top: 0;
  z-index: 100;
}
.header-left  { display: flex; align-items: center; gap: 12px; }
.logo { font-size: 28px; }
h1 { font-size: 18px; font-weight: 700; color: #7eb8f7; }
.version { font-size: 11px; color: #3d6080; margin-top: 1px; }
.status-dot {
  width: 9px; height: 9px; background: #22c55e; border-radius: 50%;
  box-shadow: 0 0 8px #22c55e; animation: pulse 2s infinite;
}
.status-dot.error { background: #ef4444; box-shadow: 0 0 8px #ef4444; }
@keyframes pulse { 0%,100% { opacity: 1; } 50% { opacity: 0.3; } }
.status-text { font-size: 12px; color: #22c55e; }
.status-err  { color: #ef4444 !important; }

.header-right { display: flex; align-items: center; gap: 14px; }
.refresh-info { font-size: 12px; color: #3d6080; }
.clock { font-size: 14px; color: #7eb8f7; font-weight: 600; font-variant-numeric: tabular-nums; }
.user-badge { font-size: 12px; color: #5a7fa8; background: #0a0e1a; border: 1px solid #1a3050; border-radius: 6px; padding: 4px 10px; }
.btn-logout { background: rgba(239,68,68,0.1); border: 1px solid rgba(239,68,68,0.3); color: #f87171; font-size: 12px; border-radius: 6px; padding: 4px 12px; cursor: pointer; transition: background 0.2s; }
.btn-logout:hover { background: rgba(239,68,68,0.2); }

/* Alert badge */
.alert-badge-btn {
  background: transparent;
  border: 1px solid #1a3050;
  border-radius: 6px;
  color: #4a6a8a;
  font-size: 13px;
  padding: 4px 10px;
  cursor: pointer;
  position: relative;
  transition: all 0.15s;
}
.alert-badge-btn:hover { border-color: #2d5a8e; color: #7eb8f7; }
.alert-badge-btn.has-alert { border-color: rgba(239,68,68,0.5); color: #f87171; animation: alertPulse 2s infinite; }
@keyframes alertPulse { 0%,100% { box-shadow: none; } 50% { box-shadow: 0 0 8px rgba(239,68,68,0.4); } }
.alert-count {
  position: absolute;
  top: -6px; right: -6px;
  background: #ef4444; color: #fff;
  font-size: 10px; font-weight: 700;
  border-radius: 10px; padding: 1px 5px;
  min-width: 16px; text-align: center;
}

/* Nav */
.nav {
  background: #0a0e1a;
  border-bottom: 1px solid #0d1a2a;
  display: flex;
  gap: 2px;
  padding: 0 28px;
}
.nav-btn {
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  color: #3d6080;
  font-size: 13px;
  padding: 10px 16px;
  cursor: pointer;
  transition: all 0.15s;
  margin-bottom: -1px;
}
.nav-btn:hover  { color: #5a8ab8; }
.nav-btn.active { color: #7eb8f7; border-bottom-color: #3b82f6; }

/* Main */
.main { flex: 1; padding: 22px 28px; display: flex; flex-direction: column; gap: 18px; }

.row-grid { display: grid; gap: 16px; }
.four-col  { grid-template-columns: repeat(4, 1fr); }
.three-col { grid-template-columns: repeat(3, 1fr); }
.one-col   { grid-template-columns: 1fr; }

@media (max-width: 1100px) {
  .four-col  { grid-template-columns: repeat(2, 1fr); }
  .three-col { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 640px) {
  .four-col, .three-col { grid-template-columns: 1fr; }
  .main { padding: 14px 16px; }
  .header { padding: 12px 16px; }
  .nav { padding: 0 16px; }
}

/* Footer */
.footer {
  text-align: center; padding: 14px; color: #1e3a5f;
  font-size: 11px; border-top: 1px solid #0d1a2a;
}
</style>
