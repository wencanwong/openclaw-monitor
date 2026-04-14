<template>
  <div class="alerts-page">

    <!-- 两个 Tab -->
    <div class="tabs">
      <button :class="['tab', { active: tab === 'rules' }]" @click="tab = 'rules'">
        告警规则
      </button>
      <button :class="['tab', { active: tab === 'events' }]" @click="tab = 'events'; loadEvents()">
        告警记录
        <span v-if="activeCount > 0" class="badge-dot">{{ activeCount }}</span>
      </button>
    </div>

    <!-- ── 告警规则 ── -->
    <div v-if="tab === 'rules'" class="section">
      <div class="section-header">
        <span class="section-title">告警规则管理</span>
        <button class="btn-add" @click="openRuleForm()">+ 新建规则</button>
      </div>

      <div v-if="rulesError" class="err-msg">{{ rulesError }}</div>

      <div class="table-wrap" v-if="rules.length > 0">
        <table>
          <thead>
            <tr>
              <th>规则名</th>
              <th>指标</th>
              <th>条件</th>
              <th>阈值</th>
              <th>持续时长</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in rules" :key="r.id">
              <td>{{ r.name }}</td>
              <td><span class="metric-tag">{{ metricLabel(r.metric) }}</span></td>
              <td>{{ opLabel(r.operator) }}</td>
              <td class="val">{{ r.threshold }}{{ metricUnit(r.metric) }}</td>
              <td>{{ r.duration_s === 0 ? '立即' : r.duration_s + 's' }}</td>
              <td>
                <span :class="['status-badge', r.enabled ? 'on' : 'off']">
                  {{ r.enabled ? '启用' : '停用' }}
                </span>
              </td>
              <td class="actions">
                <button class="btn-edit" @click="openRuleForm(r)">编辑</button>
                <button class="btn-del" @click="deleteRule(r.id)">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-else-if="!rulesError" class="empty-msg">暂无规则，点击「新建规则」创建第一条告警规则。</div>
    </div>

    <!-- ── 告警记录 ── -->
    <div v-if="tab === 'events'" class="section">
      <div class="section-header">
        <span class="section-title">告警记录</span>
        <div class="filter-row">
          <button :class="['filter-btn', { active: eventFilter === '' }]"      @click="setFilter('')">全部</button>
          <button :class="['filter-btn', { active: eventFilter === 'active' }]"  @click="setFilter('active')">
            活跃 <span v-if="activeCount > 0" class="badge-dot">{{ activeCount }}</span>
          </button>
          <button :class="['filter-btn', { active: eventFilter === 'resolved' }]" @click="setFilter('resolved')">已恢复</button>
        </div>
      </div>

      <div v-if="eventsError" class="err-msg">{{ eventsError }}</div>

      <div class="table-wrap" v-if="events.length > 0">
        <table>
          <thead>
            <tr>
              <th>规则</th>
              <th>指标</th>
              <th>当前值</th>
              <th>阈值</th>
              <th>触发时间</th>
              <th>恢复时间</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="e in events" :key="e.id" :class="{ 'row-active': e.status === 'active' }">
              <td>{{ e.rule_name }}</td>
              <td><span class="metric-tag">{{ metricLabel(e.metric) }}</span></td>
              <td :class="e.status === 'active' ? 'crit' : ''">{{ e.value }}{{ metricUnit(e.metric) }}</td>
              <td>{{ e.threshold }}{{ metricUnit(e.metric) }}</td>
              <td class="ts">{{ fmtTime(e.triggered_at) }}</td>
              <td class="ts">{{ e.resolved_at ? fmtTime(e.resolved_at) : '-' }}</td>
              <td>
                <span :class="['status-badge', e.status === 'active' ? 'on active-pulse' : 'off']">
                  {{ e.status === 'active' ? '活跃' : '已恢复' }}
                </span>
              </td>
              <td class="actions">
                <button
                  v-if="e.status === 'active'"
                  class="btn-edit"
                  @click="resolveEvent(e.id)"
                >手动恢复</button>
                <span v-else class="muted">-</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-else-if="!eventsError" class="empty-msg">暂无告警记录。</div>
    </div>

    <!-- ── 规则表单弹层 ── -->
    <div v-if="showForm" class="modal-overlay" @click.self="showForm = false">
      <div class="modal">
        <div class="modal-title">{{ editing ? '编辑规则' : '新建规则' }}</div>
        <div class="form-group">
          <label>规则名称</label>
          <input v-model="form.name" placeholder="如：CPU 过高" class="inp" />
        </div>
        <div class="form-row">
          <div class="form-group">
            <label>监控指标</label>
            <select v-model="form.metric" class="sel">
              <option value="cpu">CPU 使用率 (%)</option>
              <option value="memory">内存使用率 (%)</option>
              <option value="disk">磁盘使用率 (%)</option>
              <option value="net_send">发送速率 (B/s)</option>
              <option value="net_recv">接收速率 (B/s)</option>
              <option value="load1">1 分钟负载</option>
            </select>
          </div>
          <div class="form-group">
            <label>条件</label>
            <select v-model="form.operator" class="sel">
              <option value="gt">&gt; 大于</option>
              <option value="gte">&ge; 大于等于</option>
              <option value="lt">&lt; 小于</option>
              <option value="lte">&le; 小于等于</option>
            </select>
          </div>
        </div>
        <div class="form-row">
          <div class="form-group">
            <label>阈值 {{ metricUnit(form.metric) }}</label>
            <input v-model.number="form.threshold" type="number" class="inp" />
          </div>
          <div class="form-group">
            <label>持续时长（秒，0 = 立即）</label>
            <input v-model.number="form.duration_s" type="number" min="0" class="inp" />
          </div>
        </div>
        <div class="form-group toggle-row">
          <label>启用</label>
          <input type="checkbox" v-model="form.enabled" class="chk" />
        </div>
        <div v-if="formError" class="err-msg">{{ formError }}</div>
        <div class="modal-footer">
          <button class="btn-cancel" @click="showForm = false">取消</button>
          <button class="btn-save" @click="saveRule" :disabled="saving">
            {{ saving ? '保存中…' : '保存' }}
          </button>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import {
  fetchAlertRules, createAlertRule, updateAlertRule, deleteAlertRule,
  fetchAlertEvents, fetchActiveAlertCount, resolveAlertEvent,
} from '../api.js'

const tab = ref('rules')

// ── 规则 ──────────────────────────────────────────────────
const rules       = ref([])
const rulesError  = ref('')

async function loadRules() {
  rulesError.value = ''
  try { rules.value = await fetchAlertRules() }
  catch (e) { rulesError.value = e.message }
}

async function deleteRule(id) {
  if (!confirm('确认删除该规则？')) return
  try {
    await deleteAlertRule(id)
    rules.value = rules.value.filter(r => r.id !== id)
  } catch (e) {
    alert(e.message)
  }
}

// ── 规则表单 ──────────────────────────────────────────────
const showForm = ref(false)
const editing  = ref(null)
const saving   = ref(false)
const formError = ref('')
const form = ref({ name: '', metric: 'cpu', operator: 'gt', threshold: 80, duration_s: 0, enabled: true })

function openRuleForm(rule = null) {
  editing.value = rule
  formError.value = ''
  form.value = rule
    ? { name: rule.name, metric: rule.metric, operator: rule.operator, threshold: rule.threshold, duration_s: rule.duration_s, enabled: rule.enabled }
    : { name: '', metric: 'cpu', operator: 'gt', threshold: 80, duration_s: 0, enabled: true }
  showForm.value = true
}

async function saveRule() {
  if (!form.value.name.trim()) { formError.value = '规则名称不能为空'; return }
  saving.value = true
  formError.value = ''
  try {
    if (editing.value) {
      const updated = await updateAlertRule(editing.value.id, form.value)
      const idx = rules.value.findIndex(r => r.id === editing.value.id)
      if (idx >= 0) rules.value[idx] = updated
    } else {
      const created = await createAlertRule(form.value)
      rules.value.push(created)
    }
    showForm.value = false
  } catch (e) {
    formError.value = e.message
  } finally {
    saving.value = false
  }
}

// ── 告警事件 ──────────────────────────────────────────────
const events       = ref([])
const eventsError  = ref('')
const eventFilter  = ref('')
const activeCount  = ref(0)

async function loadActiveCount() {
  try {
    const r = await fetchActiveAlertCount()
    activeCount.value = r.active || 0
  } catch {}
}

async function loadEvents() {
  eventsError.value = ''
  try {
    events.value = await fetchAlertEvents(eventFilter.value)
  } catch (e) {
    eventsError.value = e.message
  }
}

function setFilter(f) {
  eventFilter.value = f
  loadEvents()
}

async function resolveEvent(id) {
  try {
    const updated = await resolveAlertEvent(id)
    const idx = events.value.findIndex(e => e.id === id)
    if (idx >= 0) events.value[idx] = updated
    activeCount.value = Math.max(0, activeCount.value - 1)
  } catch (e) {
    alert(e.message)
  }
}

// ── 格式化 ────────────────────────────────────────────────
const METRIC_LABELS = {
  cpu: 'CPU', memory: '内存', disk: '磁盘',
  net_send: '发送速率', net_recv: '接收速率', load1: '负载 1m',
}
const METRIC_UNITS = { cpu: '%', memory: '%', disk: '%', net_send: ' B/s', net_recv: ' B/s', load1: '' }
const OP_LABELS = { gt: '>', gte: '≥', lt: '<', lte: '≤' }

function metricLabel(m) { return METRIC_LABELS[m] || m }
function metricUnit(m) { return METRIC_UNITS[m] || '' }
function opLabel(op) { return OP_LABELS[op] || op }

function fmtTime(iso) {
  if (!iso) return '-'
  const d = new Date(iso)
  return `${d.getMonth()+1}/${d.getDate()} ${d.getHours().toString().padStart(2,'0')}:${d.getMinutes().toString().padStart(2,'0')}`
}

// ── 挂载 ──────────────────────────────────────────────────
onMounted(() => {
  loadRules()
  loadActiveCount()
})

// 暴露 activeCount 供父组件使用
defineExpose({ activeCount, loadActiveCount })
</script>

<style scoped>
.alerts-page { display: flex; flex-direction: column; gap: 18px; }

/* Tabs */
.tabs { display: flex; gap: 4px; }
.tab {
  background: #0a0e1a;
  border: 1px solid #1a3050;
  border-bottom: none;
  color: #4a6a8a;
  font-size: 13px;
  padding: 8px 20px;
  border-radius: 8px 8px 0 0;
  cursor: pointer;
  position: relative;
  transition: all 0.15s;
}
.tab.active { background: #0f1624; color: #7eb8f7; border-color: #2d5a8e; }
.tab:hover:not(.active) { color: #5a8ab8; }

.badge-dot {
  display: inline-block;
  background: #ef4444;
  color: #fff;
  font-size: 10px;
  border-radius: 10px;
  padding: 1px 6px;
  margin-left: 6px;
  vertical-align: middle;
}

/* Section */
.section {
  background: #0f1624;
  border: 1px solid #1a3050;
  border-radius: 0 12px 12px 12px;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}
.section-title { font-size: 13px; font-weight: 600; color: #7eb8f7; }

.btn-add {
  background: rgba(59,130,246,0.15);
  border: 1px solid rgba(59,130,246,0.4);
  color: #60a5fa;
  font-size: 12px;
  padding: 6px 16px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s;
}
.btn-add:hover { background: rgba(59,130,246,0.25); }

/* Table */
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th { color: #3d6080; font-weight: 500; padding: 8px 10px; text-align: left; border-bottom: 1px solid #0d1a2a; white-space: nowrap; }
td { padding: 9px 10px; border-bottom: 1px solid #0a0e1a; color: #b0c4d8; vertical-align: middle; }
tr:last-child td { border-bottom: none; }
tr.row-active { background: rgba(239,68,68,0.04); }
tr:hover td { background: rgba(255,255,255,0.02); }

.metric-tag {
  background: #0a0e1a;
  border: 1px solid #1a3050;
  border-radius: 4px;
  padding: 2px 7px;
  font-size: 11px;
  color: #5a8ab8;
}
.val { color: #e2eaf8; font-weight: 600; }
.ts { color: #3d6080; font-size: 11px; white-space: nowrap; }
.crit { color: #f87171; font-weight: 600; }
.muted { color: #2d4a6b; }

.status-badge {
  display: inline-block;
  border-radius: 4px;
  padding: 2px 8px;
  font-size: 11px;
  font-weight: 500;
}
.status-badge.on { background: rgba(34,197,94,0.12); color: #22c55e; border: 1px solid rgba(34,197,94,0.3); }
.status-badge.off { background: rgba(100,116,139,0.12); color: #64748b; border: 1px solid rgba(100,116,139,0.3); }
.status-badge.active-pulse { animation: apulse 2s infinite; }
@keyframes apulse {
  0%,100% { box-shadow: 0 0 0 0 rgba(239,68,68,0); }
  50% { box-shadow: 0 0 6px 2px rgba(239,68,68,0.4); }
}

.actions { display: flex; gap: 6px; }
.btn-edit, .btn-del {
  font-size: 11px; padding: 3px 10px; border-radius: 5px; cursor: pointer; border: 1px solid;
  transition: all 0.15s;
}
.btn-edit { background: rgba(59,130,246,0.1); border-color: rgba(59,130,246,0.3); color: #60a5fa; }
.btn-edit:hover { background: rgba(59,130,246,0.2); }
.btn-del { background: rgba(239,68,68,0.1); border-color: rgba(239,68,68,0.3); color: #f87171; }
.btn-del:hover { background: rgba(239,68,68,0.2); }

/* Filter */
.filter-row { display: flex; gap: 6px; }
.filter-btn {
  background: #0a0e1a; border: 1px solid #1a3050;
  color: #4a6a8a; font-size: 11px; padding: 4px 12px; border-radius: 5px; cursor: pointer;
  transition: all 0.15s;
}
.filter-btn.active { border-color: #3b82f6; color: #60a5fa; }
.filter-btn:hover:not(.active) { color: #5a8ab8; }

/* Modal */
.modal-overlay {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.6);
  display: flex; align-items: center; justify-content: center;
  z-index: 200;
}
.modal {
  background: #0d1424;
  border: 1px solid #1a3050;
  border-radius: 14px;
  padding: 28px 32px;
  width: 480px;
  max-width: 95vw;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.modal-title { font-size: 15px; font-weight: 700; color: #7eb8f7; }

.form-group { display: flex; flex-direction: column; gap: 5px; flex: 1; }
.form-row { display: flex; gap: 14px; }
label { font-size: 11px; color: #4a6a8a; text-transform: uppercase; letter-spacing: 0.8px; }

.inp, .sel {
  background: #0a0e1a;
  border: 1px solid #1a3050;
  border-radius: 7px;
  color: #c0d0e0;
  font-size: 13px;
  padding: 8px 12px;
  outline: none;
  transition: border-color 0.15s;
  width: 100%;
  box-sizing: border-box;
}
.inp:focus, .sel:focus { border-color: #2d5a8e; }
.sel { appearance: none; cursor: pointer; }

.toggle-row { flex-direction: row; align-items: center; }
.chk { width: 16px; height: 16px; cursor: pointer; accent-color: #3b82f6; }

.modal-footer { display: flex; justify-content: flex-end; gap: 10px; margin-top: 4px; }
.btn-cancel {
  background: transparent; border: 1px solid #1a3050; color: #4a6a8a;
  font-size: 13px; padding: 8px 20px; border-radius: 7px; cursor: pointer;
}
.btn-save {
  background: rgba(59,130,246,0.2); border: 1px solid rgba(59,130,246,0.5); color: #60a5fa;
  font-size: 13px; padding: 8px 20px; border-radius: 7px; cursor: pointer; font-weight: 600;
  transition: all 0.15s;
}
.btn-save:hover:not(:disabled) { background: rgba(59,130,246,0.35); }
.btn-save:disabled { opacity: 0.4; cursor: default; }

.err-msg { color: #f87171; font-size: 12px; background: #1a0f0f; border: 1px solid #3a1010; border-radius: 7px; padding: 10px 14px; }
.empty-msg { color: #4a6a8a; font-size: 13px; text-align: center; padding: 24px 0; }
</style>
