<template>
  <div class="card">
    <div class="card-header">
      <div class="card-title">🧠 智能性能分析</div>
      <div class="header-right">
        <div class="score-wrap">
          <span class="score-label">健康分</span>
          <span class="score" :class="scoreClass">{{ data ? data.score : '--' }}</span>
        </div>
        <button class="btn-ai" @click="runAI" :disabled="aiLoading">
          <span v-if="aiLoading">⏳ 分析中...</span>
          <span v-else>✨ AI 深度诊断</span>
        </button>
      </div>
    </div>

    <!-- 摘要 -->
    <div class="summary" v-if="data">{{ data.summary }}</div>

    <!-- 趋势 -->
    <div class="trends" v-if="data?.trend">
      <div class="trend-item" v-for="(val, key) in data.trend" :key="key">
        <span class="trend-key">{{ trendLabel[key] }}</span>
        <span class="trend-val" :class="trendClass(val)">
          {{ trendIcon(val) }} {{ trendText(val) }}
        </span>
      </div>
    </div>

    <!-- 告警列表 -->
    <div class="issues" v-if="data?.issues?.length">
      <div
        class="issue-item"
        v-for="(issue, i) in data.issues"
        :key="i"
        :class="issue.level"
      >
        <div class="issue-header">
          <span class="issue-icon">{{ levelIcon[issue.level] }}</span>
          <span class="issue-title">{{ issue.title }}</span>
          <span class="issue-badge" :class="issue.level">{{ levelText[issue.level] }}</span>
        </div>
        <div class="issue-detail">{{ issue.detail }}</div>
        <div class="issue-suggest">💡 {{ issue.suggestion }}</div>
      </div>
    </div>
    <div class="no-issues" v-else-if="data">
      ✅ 未发现性能问题
    </div>

    <!-- AI 报告 -->
    <div class="ai-report" v-if="aiReport">
      <div class="ai-title">🤖 Claude AI 诊断报告</div>
      <div class="ai-content">{{ aiReport }}</div>
    </div>

    <div class="loading" v-if="!data">加载中...</div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { getToken } from '../api.js'

const props = defineProps({
  analysisData: Object,
})

const data = computed(() => props.analysisData)
const aiLoading = ref(false)
const aiReport = ref('')

const scoreClass = computed(() => {
  if (!data.value) return ''
  const s = data.value.score
  if (s >= 90) return 'score-ok'
  if (s >= 70) return 'score-warn'
  return 'score-crit'
})

const levelIcon = { info: 'ℹ️', warning: '⚠️', critical: '🔴' }
const levelText = { info: '提示', warning: '警告', critical: '危险' }
const trendLabel = { cpu: 'CPU 趋势', mem: '内存趋势', disk: '磁盘趋势' }

function trendIcon(v) {
  return v === 'rising' ? '📈' : v === 'falling' ? '📉' : '➡️'
}
function trendText(v) {
  return v === 'rising' ? '上升' : v === 'falling' ? '下降' : '稳定'
}
function trendClass(v) {
  return v === 'rising' ? 'trend-up' : v === 'falling' ? 'trend-down' : 'trend-flat'
}

async function runAI() {
  aiLoading.value = true
  aiReport.value = ''
  try {
    const res = await fetch('/api/analysis/ai', {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${getToken()}` }
    })
    const d = await res.json()
    aiReport.value = d.ai_report || '暂无报告'
  } catch (e) {
    aiReport.value = '请求失败：' + e.message
  } finally {
    aiLoading.value = false
  }
}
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
  top: 0; left: 0; right: 0; height: 2px;
  background: linear-gradient(90deg, #22c55e, #3b82f6, #8b5cf6);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
  flex-wrap: wrap;
  gap: 10px;
}
.card-title {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 1.5px;
  color: #4a6a8a;
}
.header-right { display: flex; align-items: center; gap: 12px; }

/* 健康分 */
.score-wrap { display: flex; align-items: center; gap: 6px; }
.score-label { font-size: 11px; color: #4a6a8a; }
.score { font-size: 28px; font-weight: 800; font-variant-numeric: tabular-nums; }
.score-ok   { color: #22c55e; }
.score-warn { color: #f59e0b; }
.score-crit { color: #ef4444; }

/* AI 按钮 */
.btn-ai {
  background: linear-gradient(135deg, #4f46e5, #7c3aed);
  border: none; border-radius: 6px;
  color: #fff; font-size: 12px; font-weight: 600;
  padding: 6px 14px; cursor: pointer;
  transition: opacity 0.2s;
}
.btn-ai:hover:not(:disabled) { opacity: 0.85; }
.btn-ai:disabled { opacity: 0.4; cursor: not-allowed; }

/* 摘要 */
.summary {
  font-size: 13px; color: #b8cceb;
  padding: 10px 14px;
  background: #0a0e1a;
  border-radius: 8px;
  margin-bottom: 14px;
  border-left: 3px solid #3b82f6;
}

/* 趋势 */
.trends {
  display: flex; gap: 16px; margin-bottom: 14px; flex-wrap: wrap;
}
.trend-item { display: flex; align-items: center; gap: 6px; font-size: 12px; }
.trend-key  { color: #4a6a8a; }
.trend-up   { color: #f59e0b; }
.trend-down { color: #22c55e; }
.trend-flat { color: #4a6a8a; }

/* 告警 */
.issues { display: flex; flex-direction: column; gap: 8px; }
.issue-item {
  padding: 12px 14px;
  border-radius: 8px;
  border-left: 3px solid;
}
.issue-item.critical { background: rgba(239,68,68,0.07); border-color: #ef4444; }
.issue-item.warning  { background: rgba(245,158,11,0.07); border-color: #f59e0b; }
.issue-item.info     { background: rgba(59,130,246,0.07); border-color: #3b82f6; }

.issue-header { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }
.issue-title  { font-size: 13px; font-weight: 600; color: #e2eaf8; flex: 1; }
.issue-badge  {
  font-size: 10px; padding: 2px 7px; border-radius: 4px; font-weight: 600;
}
.issue-badge.critical { background: rgba(239,68,68,0.2); color: #ef4444; }
.issue-badge.warning  { background: rgba(245,158,11,0.2); color: #f59e0b; }
.issue-badge.info     { background: rgba(59,130,246,0.2); color: #60a5fa; }

.issue-detail  { font-size: 12px; color: #7a9fc8; margin-bottom: 4px; }
.issue-suggest { font-size: 12px; color: #4a6a8a; }

.no-issues {
  text-align: center; color: #22c55e; font-size: 13px;
  padding: 20px; background: rgba(34,197,94,0.05); border-radius: 8px;
}

/* AI 报告 */
.ai-report {
  margin-top: 14px;
  background: rgba(79,70,229,0.08);
  border: 1px solid rgba(79,70,229,0.3);
  border-radius: 8px;
  padding: 14px;
}
.ai-title { font-size: 11px; color: #818cf8; font-weight: 600; margin-bottom: 8px; letter-spacing: 0.5px; }
.ai-content { font-size: 13px; color: #b8cceb; line-height: 1.7; white-space: pre-wrap; }

.loading { text-align: center; color: #4a6a8a; padding: 20px; }
</style>
