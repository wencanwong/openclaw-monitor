<template>
  <div class="login-wrap">
    <div class="login-box">
      <!-- Logo -->
      <div class="logo-area">
        <span class="logo">🦞</span>
        <h1>OpenClaw Monitor</h1>
        <p class="subtitle">系统监控面板</p>
      </div>

      <!-- Form -->
      <form @submit.prevent="handleLogin" class="form">
        <div class="field">
          <label>用户名</label>
          <div class="input-wrap">
            <span class="icon">👤</span>
            <input
              v-model="username"
              type="text"
              placeholder="请输入用户名"
              autocomplete="username"
              :disabled="loading"
              required
            />
          </div>
        </div>

        <div class="field">
          <label>密码</label>
          <div class="input-wrap">
            <span class="icon">🔒</span>
            <input
              v-model="password"
              :type="showPw ? 'text' : 'password'"
              placeholder="请输入密码"
              autocomplete="current-password"
              :disabled="loading"
              required
            />
            <button type="button" class="toggle-pw" @click="showPw = !showPw" tabindex="-1">
              {{ showPw ? '🙈' : '👁️' }}
            </button>
          </div>
        </div>

        <!-- 错误提示 -->
        <div v-if="error" class="error-msg">
          ⚠️ {{ error }}
        </div>

        <!-- 锁定提示 -->
        <div v-if="locked" class="error-msg locked">
          🔒 登录失败次数过多，已暂时锁定
        </div>

        <button type="submit" class="btn-login" :disabled="loading || locked">
          <span v-if="loading" class="spinner">⏳</span>
          <span v-else>登 录</span>
        </button>

        <div class="attempts-hint" v-if="failCount > 0">
          已失败 {{ failCount }} / 5 次，超出后将锁定 15 分钟
        </div>
      </form>

      <div class="footer-hint">
        <span class="dot"></span> 所有数据均加密传输（JWT）
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { login } from '../api.js'

const emit = defineEmits(['logged-in'])

const username = ref('')
const password = ref('')
const showPw   = ref(false)
const loading  = ref(false)
const error    = ref('')
const locked   = ref(false)
const failCount = ref(0)

async function handleLogin() {
  error.value = ''
  loading.value = true
  try {
    const data = await login(username.value, password.value)
    emit('logged-in', data.username)
  } catch (e) {
    failCount.value++
    if (e.message.includes('锁定') || e.message.includes('429') || e.message.includes('过多')) {
      locked.value = true
      error.value = e.message
    } else {
      error.value = e.message || '登录失败，请检查用户名和密码'
    }
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-wrap {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #07090f;
  background-image:
    radial-gradient(ellipse at 20% 50%, rgba(59,130,246,0.07) 0%, transparent 60%),
    radial-gradient(ellipse at 80% 20%, rgba(139,92,246,0.07) 0%, transparent 60%);
}

.login-box {
  width: 380px;
  background: #0f1624;
  border: 1px solid #1a3050;
  border-radius: 16px;
  padding: 40px 36px 32px;
  box-shadow: 0 20px 60px rgba(0,0,0,0.5);
  position: relative;
  overflow: hidden;
}
.login-box::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 3px;
  background: linear-gradient(90deg, #3b82f6, #8b5cf6, #ec4899);
}

.logo-area {
  text-align: center;
  margin-bottom: 32px;
}
.logo { font-size: 48px; display: block; margin-bottom: 10px; }
h1 { font-size: 20px; font-weight: 700; color: #7eb8f7; margin-bottom: 4px; }
.subtitle { font-size: 12px; color: #3d6080; }

.form { display: flex; flex-direction: column; gap: 18px; }

.field { display: flex; flex-direction: column; gap: 7px; }
label { font-size: 12px; color: #5a7fa8; font-weight: 500; letter-spacing: 0.5px; }

.input-wrap {
  display: flex;
  align-items: center;
  background: #0a0e1a;
  border: 1px solid #1a3050;
  border-radius: 8px;
  padding: 0 12px;
  transition: border-color 0.2s;
  gap: 8px;
}
.input-wrap:focus-within { border-color: #3b82f6; box-shadow: 0 0 0 3px rgba(59,130,246,0.1); }

.icon { font-size: 14px; flex-shrink: 0; }

input {
  flex: 1;
  background: transparent;
  border: none;
  outline: none;
  color: #d8e4f8;
  font-size: 14px;
  padding: 12px 0;
}
input::placeholder { color: #2d4a6b; }
input:disabled { opacity: 0.5; }

.toggle-pw {
  background: none;
  border: none;
  cursor: pointer;
  font-size: 14px;
  padding: 4px;
  opacity: 0.6;
  transition: opacity 0.2s;
}
.toggle-pw:hover { opacity: 1; }

.error-msg {
  background: rgba(239,68,68,0.1);
  border: 1px solid rgba(239,68,68,0.3);
  border-radius: 8px;
  padding: 10px 14px;
  font-size: 13px;
  color: #f87171;
}
.locked {
  background: rgba(245,158,11,0.1);
  border-color: rgba(245,158,11,0.3);
  color: #fbbf24;
}

.btn-login {
  background: linear-gradient(135deg, #3b82f6, #8b5cf6);
  border: none;
  border-radius: 8px;
  color: #fff;
  font-size: 15px;
  font-weight: 600;
  padding: 13px;
  cursor: pointer;
  transition: opacity 0.2s, transform 0.1s;
  letter-spacing: 2px;
  margin-top: 4px;
}
.btn-login:hover:not(:disabled) { opacity: 0.9; transform: translateY(-1px); }
.btn-login:disabled { opacity: 0.4; cursor: not-allowed; }

.spinner { animation: spin 1s linear infinite; display: inline-block; }
@keyframes spin { to { transform: rotate(360deg); } }

.attempts-hint {
  text-align: center;
  font-size: 11px;
  color: #f59e0b;
  margin-top: -8px;
}

.footer-hint {
  margin-top: 24px;
  text-align: center;
  font-size: 11px;
  color: #1e3a5f;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}
.dot {
  width: 6px; height: 6px;
  background: #22c55e;
  border-radius: 50%;
  box-shadow: 0 0 6px #22c55e;
}
</style>
