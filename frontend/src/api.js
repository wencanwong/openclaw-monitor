// API 层 - 统一管理请求、Token、认证
const BASE_URL = import.meta.env.VITE_API_URL || ''

// ─── Token 管理 ────────────────────────────────────────

const TOKEN_KEY = 'oc_monitor_token'
const USER_KEY  = 'oc_monitor_user'

export function getToken()  { return localStorage.getItem(TOKEN_KEY) }
export function getUser()   { return localStorage.getItem(USER_KEY) }
export function isLoggedIn(){ return !!getToken() }

export function saveAuth(token, username) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, username)
}

export function clearAuth() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

// ─── 请求封装 ──────────────────────────────────────────

async function request(path, options = {}) {
  const token = getToken()
  const headers = { 'Content-Type': 'application/json', ...options.headers }
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(`${BASE_URL}${path}`, { ...options, headers })

  if (res.status === 401) {
    clearAuth()
    window.dispatchEvent(new Event('auth:logout'))
    throw new Error('未授权，请重新登录')
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

// ─── API 接口 ──────────────────────────────────────────

export async function login(username, password) {
  const data = await request('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  })
  saveAuth(data.access_token, data.username)
  return data
}

export async function logout() {
  clearAuth()
}

export async function fetchStats() {
  return request('/api/stats')
}

export async function fetchHealth() {
  return request('/api/health')
}

// ─── 指标历史 ──────────────────────────────────────────

export async function fetchMetricHistory(range = '1h') {
  return request(`/api/metrics/history?range=${range}`)
}

// ─── 告警规则 ──────────────────────────────────────────

export async function fetchAlertRules() {
  return request('/api/alerts/rules')
}

export async function createAlertRule(data) {
  return request('/api/alerts/rules', { method: 'POST', body: JSON.stringify(data) })
}

export async function updateAlertRule(id, data) {
  return request(`/api/alerts/rules/${id}`, { method: 'PUT', body: JSON.stringify(data) })
}

export async function deleteAlertRule(id) {
  const token = getToken()
  const res = await fetch(`${BASE_URL}/api/alerts/rules/${id}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${token}` },
  })
  if (res.status === 401) { clearAuth(); window.dispatchEvent(new Event('auth:logout')); throw new Error('未授权') }
  if (!res.ok) { const e = await res.json().catch(() => ({})); throw new Error(e.detail || `HTTP ${res.status}`) }
}

// ─── 告警事件 ──────────────────────────────────────────

export async function fetchAlertEvents(status = '') {
  const qs = status ? `?status=${status}` : ''
  return request(`/api/alerts/events${qs}`)
}

export async function fetchActiveAlertCount() {
  return request('/api/alerts/events/count')
}

export async function resolveAlertEvent(id) {
  return request(`/api/alerts/events/${id}/resolve`, { method: 'PATCH' })
}

// ─── 通知渠道 ──────────────────────────────────────────

export async function fetchNotifyChannels() {
  return request('/api/notify/channels')
}

export async function createNotifyChannel(data) {
  return request('/api/notify/channels', { method: 'POST', body: JSON.stringify(data) })
}

export async function updateNotifyChannel(id, data) {
  return request(`/api/notify/channels/${id}`, { method: 'PUT', body: JSON.stringify(data) })
}

export async function deleteNotifyChannel(id) {
  const token = getToken()
  const res = await fetch(`${BASE_URL}/api/notify/channels/${id}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${token}` },
  })
  if (res.status === 401) { clearAuth(); window.dispatchEvent(new Event('auth:logout')); throw new Error('未授权') }
  if (!res.ok) { const e = await res.json().catch(() => ({})); throw new Error(e.detail || `HTTP ${res.status}`) }
}

export async function testNotifyChannel(id) {
  return request(`/api/notify/channels/${id}/test`, { method: 'POST' })
}

// ─── 格式化工具 ────────────────────────────────────────

export function fmtBytes(bytes) {
  if (bytes >= 1e9) return (bytes / 1e9).toFixed(1) + ' GB'
  if (bytes >= 1e6) return (bytes / 1e6).toFixed(1) + ' MB'
  if (bytes >= 1e3) return (bytes / 1e3).toFixed(0) + ' KB'
  return bytes + ' B'
}

export function colorClass(pct) {
  if (pct >= 90) return 'crit'
  if (pct >= 70) return 'warn'
  return 'ok'
}
