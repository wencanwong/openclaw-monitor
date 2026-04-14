<template>
  <div class="history-page">
    <!-- 时间范围选择 -->
    <div class="toolbar">
      <span class="toolbar-title">📈 历史趋势</span>
      <div class="range-btns">
        <button
          v-for="r in ranges" :key="r.value"
          :class="['range-btn', { active: range === r.value }]"
          @click="changeRange(r.value)"
        >{{ r.label }}</button>
      </div>
      <button class="refresh-btn" @click="load" :disabled="loading">
        {{ loading ? '加载中…' : '刷新' }}
      </button>
    </div>

    <div v-if="error" class="err-msg">{{ error }}</div>
    <div v-if="!error && points.length === 0 && !loading" class="empty-msg">
      暂无历史数据，系统每 60 秒采集一次，请稍后再查看。
    </div>

    <!-- 图表网格 -->
    <div v-if="points.length > 0" class="charts-grid">
      <div class="chart-card" v-for="chart in chartDefs" :key="chart.key">
        <div class="chart-title">{{ chart.label }}</div>
        <canvas :ref="el => canvasRefs[chart.key] = el" height="160"></canvas>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import {
  Chart,
  LineController,
  LineElement,
  PointElement,
  LinearScale,
  TimeScale,
  CategoryScale,
  Filler,
  Tooltip,
} from 'chart.js'
import { fetchMetricHistory, fmtBytes } from '../api.js'

Chart.register(LineController, LineElement, PointElement, LinearScale, TimeScale, CategoryScale, Filler, Tooltip)

// ── 数据 ──────────────────────────────────────────────────
const ranges = [
  { value: '1h',  label: '1 小时' },
  { value: '6h',  label: '6 小时' },
  { value: '24h', label: '24 小时' },
  { value: '7d',  label: '7 天' },
]

const chartDefs = [
  { key: 'cpu',      label: '⚡ CPU 使用率 (%)',       color: '#60a5fa', unit: '%' },
  { key: 'memory',   label: '🧠 内存使用率 (%)',        color: '#a78bfa', unit: '%' },
  { key: 'disk',     label: '💾 磁盘使用率 (%)',        color: '#fbbf24', unit: '%' },
  { key: 'net_send', label: '📤 发送速率 (bytes/s)',    color: '#34d399', unit: 'B/s' },
  { key: 'net_recv', label: '📥 接收速率 (bytes/s)',    color: '#f87171', unit: 'B/s' },
  { key: 'load1',    label: '📊 1 分钟负载',            color: '#fb923c', unit: '' },
]

const range   = ref('1h')
const loading = ref(false)
const error   = ref('')
const points  = ref([])
const canvasRefs = {}
const chartInstances = {}

// ── 加载数据 ──────────────────────────────────────────────
async function load() {
  loading.value = true
  error.value = ''
  try {
    points.value = await fetchMetricHistory(range.value)
    await nextTick()
    renderCharts()
  } catch (e) {
    error.value = e.message || '加载失败'
  } finally {
    loading.value = false
  }
}

function changeRange(r) {
  range.value = r
  load()
}

// ── 渲染图表 ─────────────────────────────────────────────
function renderCharts() {
  const labels = points.value.map(p => {
    const d = new Date(p.ts)
    if (range.value === '7d') {
      return `${d.getMonth()+1}/${d.getDate()} ${d.getHours().toString().padStart(2,'0')}:00`
    }
    return `${d.getHours().toString().padStart(2,'0')}:${d.getMinutes().toString().padStart(2,'0')}`
  })

  for (const def of chartDefs) {
    const canvas = canvasRefs[def.key]
    if (!canvas) continue

    const data = points.value.map(p => p[def.key] ?? 0)

    if (chartInstances[def.key]) {
      chartInstances[def.key].destroy()
    }

    chartInstances[def.key] = new Chart(canvas, {
      type: 'line',
      data: {
        labels,
        datasets: [{
          data,
          borderColor: def.color,
          backgroundColor: def.color + '22',
          borderWidth: 1.5,
          pointRadius: 0,
          pointHoverRadius: 3,
          fill: true,
          tension: 0.3,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: '#0d1424',
            borderColor: '#1a3050',
            borderWidth: 1,
            titleColor: '#7eb8f7',
            bodyColor: '#c0d0e0',
            callbacks: {
              label: ctx => {
                const v = ctx.parsed.y
                if (def.unit === 'B/s') return ' ' + fmtBytes(v) + '/s'
                if (def.unit === '%')   return ' ' + v.toFixed(1) + '%'
                return ' ' + v.toFixed(2)
              },
            },
          },
        },
        scales: {
          x: {
            ticks: {
              color: '#3d6080',
              maxTicksLimit: 8,
              maxRotation: 0,
              font: { size: 10 },
            },
            grid: { color: '#0d1a2a' },
          },
          y: {
            ticks: {
              color: '#3d6080',
              font: { size: 10 },
              callback: v => {
                if (def.unit === 'B/s') return fmtBytes(v)
                if (def.unit === '%')   return v + '%'
                return v
              },
            },
            grid: { color: '#0d1a2a' },
            min: 0,
          },
        },
      },
    })
  }
}

// ── 生命周期 ──────────────────────────────────────────────
onMounted(load)

onUnmounted(() => {
  for (const inst of Object.values(chartInstances)) {
    inst.destroy()
  }
})
</script>

<style scoped>
.history-page { display: flex; flex-direction: column; gap: 18px; }

.toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.toolbar-title { font-size: 14px; font-weight: 600; color: #7eb8f7; margin-right: 8px; }

.range-btns { display: flex; gap: 6px; }
.range-btn {
  background: #0a0e1a;
  border: 1px solid #1a3050;
  color: #4a6a8a;
  font-size: 12px;
  padding: 5px 14px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s;
}
.range-btn:hover  { border-color: #2d5a8e; color: #7eb8f7; }
.range-btn.active { border-color: #3b82f6; color: #60a5fa; background: #0d1a30; }

.refresh-btn {
  background: #0a0e1a;
  border: 1px solid #1a3050;
  color: #4a6a8a;
  font-size: 12px;
  padding: 5px 14px;
  border-radius: 6px;
  cursor: pointer;
  margin-left: auto;
  transition: all 0.15s;
}
.refresh-btn:hover:not(:disabled) { border-color: #22c55e; color: #22c55e; }
.refresh-btn:disabled { opacity: 0.4; cursor: default; }

.err-msg   { color: #f87171; font-size: 13px; padding: 12px; background: #1a0f0f; border: 1px solid #3a1010; border-radius: 8px; }
.empty-msg { color: #4a6a8a; font-size: 13px; padding: 20px; text-align: center; }

.charts-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

@media (max-width: 900px) {
  .charts-grid { grid-template-columns: 1fr; }
}

.chart-card {
  background: #0f1624;
  border: 1px solid #1a3050;
  border-radius: 12px;
  padding: 16px 18px 12px;
  position: relative;
}
.chart-card::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0; height: 2px;
  background: linear-gradient(90deg, #1d4ed8, #8b5cf6);
  border-radius: 12px 12px 0 0;
}
.chart-title {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 1.2px;
  color: #4a6a8a;
  margin-bottom: 12px;
}
canvas { width: 100% !important; }
</style>
