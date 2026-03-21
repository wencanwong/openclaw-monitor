<template>
  <div class="card">
    <div class="card-title">🖥️ 系统信息</div>
    <div class="row" v-for="item in rows" :key="item.label">
      <span class="label">{{ item.label }}</span>
      <span class="val">{{ item.value }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ system: Object, load: Object, cpuCores: Number })

const rows = computed(() => {
  if (!props.system) return []
  const s = props.system
  const l = props.load || {}
  return [
    { label: '主机名',   value: s.hostname },
    { label: '系统',     value: s.os },
    { label: '内核',     value: s.kernel },
    { label: 'Python',  value: s.python },
    { label: '运行时间', value: s.boot_time },
    { label: '进程总数', value: s.proc_count },
    { label: '负载 1m',  value: (l.m1 || 0).toFixed(2) },
    { label: '负载 5m',  value: (l.m5 || 0).toFixed(2) },
    { label: '负载 15m', value: (l.m15 || 0).toFixed(2) },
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
  background: linear-gradient(90deg, #8b5cf6, #ec4899);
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
  padding: 6px 0;
  border-bottom: 1px solid #0a0e1a;
  font-size: 13px;
}
.row:last-child { border-bottom: none; }
.label { color: #5a7fa8; flex-shrink: 0; margin-right: 10px; }
.val   { color: #b8cceb; font-weight: 500; text-align: right; word-break: break-all; }
</style>
