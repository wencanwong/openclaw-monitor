<template>
  <div class="card">
    <div class="card-title">
      <span class="icon">{{ icon }}</span>
      {{ title }}
    </div>
    <div class="card-value" :class="valueClass">{{ value }}</div>
    <div class="card-sub">{{ sub }}</div>
    <div v-if="sub2" class="card-sub2">{{ sub2 }}</div>
    <div v-if="showBar" class="progress-wrap">
      <div class="progress-track">
        <div class="progress-fill" :class="barClass" :style="{ width: pct + '%' }"></div>
      </div>
      <div class="progress-labels">
        <span>0%</span><span>50%</span><span>100%</span>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  icon: String,
  title: String,
  value: String,
  sub: String,
  sub2: String,
  valueClass: String,
  showBar: { type: Boolean, default: false },
  pct: { type: Number, default: 0 },
  barClass: { type: String, default: 'blue' },
})
</script>

<style scoped>
.card {
  background: #0f1624;
  border: 1px solid #1a3050;
  border-radius: 12px;
  padding: 22px 20px 18px;
  position: relative;
  overflow: hidden;
  transition: border-color 0.2s, box-shadow 0.2s;
}
.card:hover { border-color: #2d5a8e; box-shadow: 0 4px 24px rgba(59,130,246,0.1); }
.card::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0; height: 2px;
  background: linear-gradient(90deg, #3b82f6, #8b5cf6);
}
.card-title {
  font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;
  color: #4a6a8a; margin-bottom: 14px; display: flex; align-items: center; gap: 6px;
}
.icon { font-size: 13px; }
.card-value {
  font-size: 40px; font-weight: 800; line-height: 1;
  margin-bottom: 6px; font-variant-numeric: tabular-nums; transition: color 0.3s;
}
.card-sub  { font-size: 12px; color: #4a6a8a; min-height: 16px; }
.card-sub2 { font-size: 11px; color: #3a5a7a; margin-top: 2px; margin-bottom: 2px;
             white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

.ok      { color: #22c55e; }
.warn    { color: #f59e0b; }
.crit    { color: #ef4444; }
.default { color: #e2eaf8; }

.progress-wrap { margin-top: 12px; }
.progress-track {
  height: 7px;
  background: #0a0e1a; border: 1px solid #1a3050;
  border-radius: 4px; overflow: hidden; margin-bottom: 5px;
}
.progress-fill {
  height: 100%; border-radius: 3px; transition: width 0.7s ease;
}
.progress-labels {
  display: flex; justify-content: space-between;
  font-size: 10px; color: #2d4a6b;
}

.blue   { background: linear-gradient(90deg, #1d4ed8, #60a5fa); }
.purple { background: linear-gradient(90deg, #6d28d9, #a78bfa); }
.amber  { background: linear-gradient(90deg, #b45309, #fbbf24); }
.green  { background: linear-gradient(90deg, #166534, #4ade80); }
</style>
