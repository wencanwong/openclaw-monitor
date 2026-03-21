<template>
  <div class="card">
    <div class="card-title">⚡ 每核 CPU 使用率</div>
    <div class="cores-grid">
      <div class="core" v-for="(pct, i) in perCore" :key="i">
        <div class="core-pct" :class="colorClass(pct)">{{ pct.toFixed(0) }}%</div>
        <div class="bar-track">
          <div class="bar-fill" :class="colorClass(pct)" :style="{ height: Math.max(pct, 2) + '%' }"></div>
        </div>
        <div class="core-label">C{{ i }}</div>
      </div>
    </div>
    <!-- 图例 -->
    <div class="legend">
      <span class="legend-item ok">■ 正常 &lt;70%</span>
      <span class="legend-item warn">■ 警告 70-90%</span>
      <span class="legend-item crit">■ 危险 &gt;90%</span>
    </div>
  </div>
</template>

<script setup>
import { colorClass } from '../api.js'
defineProps({ perCore: { type: Array, default: () => [] } })
</script>

<style scoped>
.card {
  background: #0f1624; border: 1px solid #1a3050;
  border-radius: 12px; padding: 20px; position: relative; overflow: hidden;
}
.card::before {
  content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2px;
  background: linear-gradient(90deg, #f59e0b, #ef4444);
}
.card-title {
  font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;
  color: #4a6a8a; margin-bottom: 16px;
}
.cores-grid {
  display: flex; gap: 10px; align-items: flex-end; height: 100px; margin-bottom: 12px;
}
.core {
  flex: 1; display: flex; flex-direction: column; align-items: center; height: 100%; gap: 4px;
}
.core-pct {
  font-size: 11px; font-weight: 700;
  font-variant-numeric: tabular-nums; line-height: 1; min-height: 14px;
}
.bar-track {
  flex: 1; width: 100%;
  background: #0a0e1a; border: 1px solid #1a3050;
  border-radius: 4px; overflow: hidden;
  display: flex; flex-direction: column; justify-content: flex-end;
}
.bar-fill {
  width: 100%; border-radius: 3px 3px 0 0; transition: height 0.6s ease; min-height: 2px;
}
.core-label { font-size: 10px; color: #3d6080; line-height: 1; }

/* 颜色 */
.ok   { color: #22c55e; }
.warn { color: #f59e0b; }
.crit { color: #ef4444; }
.bar-fill.ok   { background: linear-gradient(180deg, #22c55e, #166534); }
.bar-fill.warn { background: linear-gradient(180deg, #f59e0b, #92400e); }
.bar-fill.crit { background: linear-gradient(180deg, #ef4444, #7f1d1d); }

/* 图例 */
.legend {
  display: flex; gap: 12px; justify-content: center;
  border-top: 1px solid #0d1a2a; padding-top: 10px;
}
.legend-item { font-size: 10px; color: #4a6a8a; }
.legend-item.ok   { color: #22c55e; }
.legend-item.warn { color: #f59e0b; }
.legend-item.crit { color: #ef4444; }
</style>
