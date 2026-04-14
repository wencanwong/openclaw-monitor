<template>
  <div class="settings-page">

    <div class="section-header">
      <span class="section-title">通知渠道配置</span>
      <button class="btn-add" @click="openForm()">+ 添加渠道</button>
    </div>

    <div v-if="loadErr" class="err-msg">{{ loadErr }}</div>

    <!-- 渠道列表 -->
    <div v-if="channels.length > 0" class="channel-list">
      <div v-for="ch in channels" :key="ch.id" class="channel-card">
        <div class="ch-left">
          <span class="ch-icon">{{ ch.type === 'webhook' ? '🔗' : '📧' }}</span>
          <div>
            <div class="ch-name">{{ ch.name }}</div>
            <div class="ch-type">{{ ch.type === 'webhook' ? 'Webhook' : '邮件' }}</div>
          </div>
        </div>
        <div class="ch-right">
          <span :class="['status-badge', ch.enabled ? 'on' : 'off']">
            {{ ch.enabled ? '启用' : '停用' }}
          </span>
          <button class="btn-test" @click="testChannel(ch.id)" :disabled="testing === ch.id">
            {{ testing === ch.id ? '测试中…' : '测试' }}
          </button>
          <button class="btn-edit" @click="openForm(ch)">编辑</button>
          <button class="btn-del" @click="removeChannel(ch.id)">删除</button>
        </div>
      </div>
    </div>
    <div v-else-if="!loadErr" class="empty-msg">
      暂无通知渠道。添加 Webhook 或邮件渠道，告警触发时自动发送通知。
    </div>

    <!-- 说明区 -->
    <div class="info-block">
      <div class="info-title">配置说明</div>
      <ul class="info-list">
        <li><b>Webhook</b>：填入 URL，告警时系统会发送 POST 请求。适用于钉钉、飞书、企业微信或自定义接口。</li>
        <li><b>邮件</b>：填写 SMTP 服务器信息，系统使用 SSL 连接发送邮件。</li>
        <li>可添加多个渠道，所有启用的渠道均会收到告警通知。</li>
      </ul>
    </div>

    <!-- 表单弹层 -->
    <div v-if="showForm" class="modal-overlay" @click.self="showForm = false">
      <div class="modal">
        <div class="modal-title">{{ editing ? '编辑渠道' : '添加渠道' }}</div>

        <div class="form-group">
          <label>渠道名称</label>
          <input v-model="form.name" placeholder="如：钉钉群机器人" class="inp" />
        </div>

        <div class="form-group" v-if="!editing">
          <label>渠道类型</label>
          <div class="type-btns">
            <button :class="['type-btn', { active: form.type === 'webhook' }]" @click="form.type = 'webhook'">
              🔗 Webhook
            </button>
            <button :class="['type-btn', { active: form.type === 'email' }]" @click="form.type = 'email'">
              📧 邮件
            </button>
          </div>
        </div>

        <!-- Webhook 配置 -->
        <template v-if="form.type === 'webhook'">
          <div class="form-group">
            <label>Webhook URL</label>
            <input v-model="form.config.url" placeholder="https://oapi.dingtalk.com/robot/send?access_token=..." class="inp" />
          </div>
          <div class="form-group">
            <label>请求体模板（可选，留空使用默认格式）</label>
            <textarea
              v-model="form.config.body_template"
              class="inp"
              rows="4"
              placeholder='{"msgtype":"text","text":{"content":"[OpenClaw 告警]\n{{message}}"}}'
            ></textarea>
          </div>
        </template>

        <!-- 邮件配置 -->
        <template v-if="form.type === 'email'">
          <div class="form-row">
            <div class="form-group">
              <label>SMTP 服务器</label>
              <input v-model="form.config.smtp_host" placeholder="smtp.qq.com" class="inp" />
            </div>
            <div class="form-group" style="max-width:100px">
              <label>端口</label>
              <input v-model.number="form.config.smtp_port" type="number" placeholder="465" class="inp" />
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>发件人邮箱</label>
              <input v-model="form.config.smtp_user" placeholder="monitor@example.com" class="inp" />
            </div>
            <div class="form-group">
              <label>授权码 / 密码</label>
              <input v-model="form.config.smtp_pass" type="password" placeholder="••••••••" class="inp" />
            </div>
          </div>
          <div class="form-group">
            <label>收件人邮箱</label>
            <input v-model="form.config.to" placeholder="admin@example.com" class="inp" />
          </div>
        </template>

        <div class="form-group toggle-row">
          <label>启用</label>
          <input type="checkbox" v-model="form.enabled" class="chk" />
        </div>

        <div v-if="formErr" class="err-msg">{{ formErr }}</div>
        <div v-if="testResult" :class="['test-result', testResult.ok ? 'ok' : 'fail']">
          {{ testResult.msg }}
        </div>

        <div class="modal-footer">
          <button class="btn-cancel" @click="showForm = false">取消</button>
          <button class="btn-save" @click="saveChannel" :disabled="saving">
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
  fetchNotifyChannels, createNotifyChannel, updateNotifyChannel,
  deleteNotifyChannel, testNotifyChannel,
} from '../api.js'

const channels = ref([])
const loadErr  = ref('')
const testing  = ref(null)
const testResult = ref(null)

async function load() {
  loadErr.value = ''
  try { channels.value = await fetchNotifyChannels() }
  catch (e) { loadErr.value = e.message }
}

async function removeChannel(id) {
  if (!confirm('确认删除该通知渠道？')) return
  try {
    await deleteNotifyChannel(id)
    channels.value = channels.value.filter(c => c.id !== id)
  } catch (e) {
    alert(e.message)
  }
}

async function testChannel(id) {
  testing.value = id
  testResult.value = null
  try {
    await testNotifyChannel(id)
    testResult.value = { ok: true, msg: '测试消息发送成功！' }
    setTimeout(() => { testResult.value = null }, 3000)
  } catch (e) {
    testResult.value = { ok: false, msg: `发送失败：${e.message}` }
    setTimeout(() => { testResult.value = null }, 5000)
  } finally {
    testing.value = null
  }
}

// ── 表单 ──────────────────────────────────────────────────
const showForm = ref(false)
const editing  = ref(null)
const saving   = ref(false)
const formErr  = ref('')
const form = ref({ name: '', type: 'webhook', enabled: true, config: {} })

function openForm(ch = null) {
  editing.value = ch
  formErr.value = ''
  testResult.value = null
  form.value = ch
    ? { name: ch.name, type: ch.type, enabled: ch.enabled, config: { ...ch.config } }
    : { name: '', type: 'webhook', enabled: true, config: {} }
  showForm.value = true
}

async function saveChannel() {
  if (!form.value.name.trim()) { formErr.value = '渠道名称不能为空'; return }
  saving.value = true
  formErr.value = ''
  try {
    const payload = { name: form.value.name, enabled: form.value.enabled, config: form.value.config }
    if (editing.value) {
      const updated = await updateNotifyChannel(editing.value.id, payload)
      const idx = channels.value.findIndex(c => c.id === editing.value.id)
      if (idx >= 0) channels.value[idx] = updated
    } else {
      const created = await createNotifyChannel({ ...payload, type: form.value.type })
      channels.value.push(created)
    }
    showForm.value = false
  } catch (e) {
    formErr.value = e.message
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.settings-page { display: flex; flex-direction: column; gap: 18px; }

.section-header {
  display: flex; align-items: center; justify-content: space-between;
}
.section-title { font-size: 14px; font-weight: 600; color: #7eb8f7; }

.btn-add {
  background: rgba(59,130,246,0.15); border: 1px solid rgba(59,130,246,0.4);
  color: #60a5fa; font-size: 12px; padding: 6px 16px; border-radius: 6px; cursor: pointer;
  transition: all 0.15s;
}
.btn-add:hover { background: rgba(59,130,246,0.25); }

/* Channel cards */
.channel-list { display: flex; flex-direction: column; gap: 10px; }
.channel-card {
  background: #0f1624; border: 1px solid #1a3050; border-radius: 10px;
  padding: 14px 18px;
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  flex-wrap: wrap;
}
.ch-left  { display: flex; align-items: center; gap: 14px; }
.ch-icon  { font-size: 22px; }
.ch-name  { font-size: 14px; color: #c0d0e0; font-weight: 600; }
.ch-type  { font-size: 11px; color: #3d6080; margin-top: 2px; }
.ch-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

.status-badge {
  display: inline-block; border-radius: 4px; padding: 2px 8px;
  font-size: 11px; font-weight: 500;
}
.status-badge.on  { background: rgba(34,197,94,0.12); color: #22c55e; border: 1px solid rgba(34,197,94,0.3); }
.status-badge.off { background: rgba(100,116,139,0.12); color: #64748b; border: 1px solid rgba(100,116,139,0.3); }

.btn-test, .btn-edit, .btn-del {
  font-size: 11px; padding: 4px 12px; border-radius: 5px; cursor: pointer; border: 1px solid;
  transition: all 0.15s;
}
.btn-test { background: rgba(34,197,94,0.1); border-color: rgba(34,197,94,0.3); color: #22c55e; }
.btn-test:hover:not(:disabled) { background: rgba(34,197,94,0.2); }
.btn-test:disabled { opacity: 0.4; cursor: default; }
.btn-edit { background: rgba(59,130,246,0.1); border-color: rgba(59,130,246,0.3); color: #60a5fa; }
.btn-edit:hover { background: rgba(59,130,246,0.2); }
.btn-del  { background: rgba(239,68,68,0.1); border-color: rgba(239,68,68,0.3); color: #f87171; }
.btn-del:hover { background: rgba(239,68,68,0.2); }

/* Info block */
.info-block {
  background: #0a0e1a; border: 1px solid #1a3050; border-radius: 10px; padding: 16px 20px;
}
.info-title { font-size: 12px; color: #4a6a8a; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 10px; }
.info-list { margin: 0; padding-left: 18px; color: #5a8ab8; font-size: 12px; line-height: 1.8; }
.info-list b { color: #7eb8f7; }

/* Modal */
.modal-overlay {
  position: fixed; inset: 0; background: rgba(0,0,0,0.6);
  display: flex; align-items: center; justify-content: center; z-index: 200;
}
.modal {
  background: #0d1424; border: 1px solid #1a3050; border-radius: 14px;
  padding: 28px 32px; width: 500px; max-width: 95vw; max-height: 90vh; overflow-y: auto;
  display: flex; flex-direction: column; gap: 14px;
}
.modal-title { font-size: 15px; font-weight: 700; color: #7eb8f7; }

.form-group { display: flex; flex-direction: column; gap: 5px; flex: 1; }
.form-row { display: flex; gap: 14px; }
label { font-size: 11px; color: #4a6a8a; text-transform: uppercase; letter-spacing: 0.8px; }

.inp {
  background: #0a0e1a; border: 1px solid #1a3050; border-radius: 7px;
  color: #c0d0e0; font-size: 13px; padding: 8px 12px; outline: none;
  width: 100%; box-sizing: border-box; resize: vertical;
  transition: border-color 0.15s; font-family: inherit;
}
.inp:focus { border-color: #2d5a8e; }

.type-btns { display: flex; gap: 8px; }
.type-btn {
  flex: 1; background: #0a0e1a; border: 1px solid #1a3050;
  color: #4a6a8a; font-size: 12px; padding: 8px; border-radius: 7px; cursor: pointer;
  transition: all 0.15s;
}
.type-btn.active { border-color: #3b82f6; color: #60a5fa; background: #0d1a30; }

.toggle-row { flex-direction: row; align-items: center; }
.chk { width: 16px; height: 16px; cursor: pointer; accent-color: #3b82f6; }

.modal-footer { display: flex; justify-content: flex-end; gap: 10px; margin-top: 4px; }
.btn-cancel { background: transparent; border: 1px solid #1a3050; color: #4a6a8a; font-size: 13px; padding: 8px 20px; border-radius: 7px; cursor: pointer; }
.btn-save {
  background: rgba(59,130,246,0.2); border: 1px solid rgba(59,130,246,0.5); color: #60a5fa;
  font-size: 13px; padding: 8px 20px; border-radius: 7px; cursor: pointer; font-weight: 600;
  transition: all 0.15s;
}
.btn-save:hover:not(:disabled) { background: rgba(59,130,246,0.35); }
.btn-save:disabled { opacity: 0.4; cursor: default; }

.err-msg { color: #f87171; font-size: 12px; background: #1a0f0f; border: 1px solid #3a1010; border-radius: 7px; padding: 10px 14px; }
.empty-msg { color: #4a6a8a; font-size: 13px; text-align: center; padding: 24px 0; }
.test-result { font-size: 12px; border-radius: 7px; padding: 10px 14px; }
.test-result.ok   { background: rgba(34,197,94,0.1); border: 1px solid rgba(34,197,94,0.3); color: #22c55e; }
.test-result.fail { background: #1a0f0f; border: 1px solid #3a1010; color: #f87171; }
</style>
