<template>
  <div class="card">
    <div class="card-title">🌐 网络</div>
    <div class="row" v-for="item in rows" :key="item.label">
      <span class="label">{{ item.label }}</span>
      <span class="val">{{ item.value }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { fmtBytes } from '../api.js'

const props = defineProps({ network: Object })

const rows = computed(() => {
  if (!props.network) return []
  const n = props.network
  return [
    { label: '📤 发送速率', value: fmtBytes(n.send_rate) + '/s' },
    { label: '📥 接收速率', value: fmtBytes(n.recv_rate) + '/s' },
    { label: '🔗 连接数',   value: n.connections },
    { label: '累计发送',     value: fmtBytes(n.bytes_sent) },
    { label: '累计接收',     value: fmtBytes(n.bytes_recv) },
  ]
})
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
  background: linear-gradient(90deg, #06b6d4, #3b82f6);
}
.card-title {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 1.5px;
  color: #5a7fa8;
  margin-bottom: 14px;
}
.row {
  display: flex;
  justify-content: space-between;
  padding: 7px 0;
  border-bottom: 1px solid #0a0e1a;
  font-size: 13px;
}
.row:last-child { border-bottom: none; }
.label { color: #5a7fa8; }
.val   { color: #b8cceb; font-weight: 500; }
</style>
