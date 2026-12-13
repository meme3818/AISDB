<template>
  <div class="page">
    <div class="stat-grid">
      <div class="stat-card">
        <div class="label">船舶档案</div>
        <div class="value">{{ overview.vesselCount ?? '-' }}<span class="unit">艘</span></div>
      </div>
      <div class="stat-card" style="border-left-color: #1fb6c1">
        <div class="label">轨迹点</div>
        <div class="value">{{ fmt(overview.trackPointCount) }}<span class="unit">条</span></div>
      </div>
      <div class="stat-card" style="border-left-color: #67c23a">
        <div class="label">有轨迹船舶</div>
        <div class="value">{{ overview.trackVesselCount ?? '-' }}<span class="unit">艘</span></div>
      </div>
      <div class="stat-card" style="border-left-color: #e6a23c">
        <div class="label">港口 / 泊位</div>
        <div class="value">{{ overview.portCount ?? '-' }}<span class="unit">/ {{ overview.berthCount ?? '-' }}</span></div>
      </div>
      <div class="stat-card" style="border-left-color: #f56c6c">
        <div class="label">当前在港</div>
        <div class="value">{{ overview.activeDockCount ?? '-' }}<span class="unit">艘</span></div>
      </div>
      <div class="stat-card" style="border-left-color: #909399">
        <div class="label">原始暂存行</div>
        <div class="value">{{ fmt(overview.rawRowCount) }}<span class="unit">行</span></div>
      </div>
    </div>

    <div class="charts">
      <div class="ais-card">
        <div class="ais-card-title">船舶类型分布</div>
        <div ref="typeChart" class="chart"></div>
      </div>
      <div class="ais-card">
        <div class="ais-card-title">轨迹点时段分布（UTC）</div>
        <div ref="hourChart" class="chart"></div>
      </div>
      <div class="ais-card">
        <div class="ais-card-title">档案数据来源</div>
        <div ref="sourceChart" class="chart"></div>
      </div>
    </div>

    <div class="bottom">
      <div class="ais-card" style="flex: 1.2">
        <div class="ais-card-title">数据表规模</div>
        <el-table :data="tables" size="small" stripe height="300">
          <el-table-column prop="name" label="表 / 视图" min-width="150" />
          <el-table-column prop="rows" label="记录数" align="right" min-width="100">
            <template #default="{ row }">{{ fmt(row.rows) }}</template>
          </el-table-column>
        </el-table>
      </div>
      <div class="ais-card" style="flex: 1.4">
        <div class="ais-card-title">数据口径与运行环境</div>
        <el-descriptions :column="1" size="small" border>
          <el-descriptions-item label="数据库版本">{{ info.dbVersion || '-' }}</el-descriptions-item>
          <el-descriptions-item label="轨迹数据来源">{{ info.trackSource || '-' }}</el-descriptions-item>
          <el-descriptions-item label="数据性质">
            <el-tag :type="info.simulated ? 'warning' : 'success'" size="small">
              {{ info.simulated ? '模拟数据' : '真实数据' }}
            </el-tag>
            <span class="muted" style="margin-left: 8px">{{ info.dataDescription }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="接口返回时间">{{ info.serverTime || '-' }}</el-descriptions-item>
          <el-descriptions-item label="统计口径">同一视图 v_data_overview / 同口径 SQL 聚合</el-descriptions-item>
        </el-descriptions>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import * as echarts from 'echarts'
import { api } from '../api'

const overview = ref({})
const info = ref({})
const tables = ref([])

const typeChart = ref(null)
const hourChart = ref(null)
const sourceChart = ref(null)
let charts = []

const palette = ['#2f7bd6', '#1fb6c1', '#67c23a', '#e6a23c', '#f56c6c', '#8e7cc3', '#41a0b8', '#d48265', '#909399']

const fmt = (v) => (v === null || v === undefined ? '-' : Number(v).toLocaleString('en-US'))

function topN(data, n = 7) {
  const sorted = [...data].sort((a, b) => b.value - a.value)
  if (sorted.length <= n) return sorted
  const head = sorted.slice(0, n)
  const rest = sorted.slice(n).reduce((s, d) => s + Number(d.value), 0)
  return [...head, { name: '其他', value: rest }]
}

function renderPie(el, data, unit) {
  const chart = echarts.init(el)
  chart.setOption({
    color: palette,
    tooltip: { trigger: 'item', formatter: `{b}<br/>{c} ${unit} ({d}%)` },
    legend: { orient: 'vertical', right: 2, top: 'middle', itemWidth: 10, itemHeight: 10, textStyle: { fontSize: 11 } },
    series: [
      {
        type: 'pie',
        radius: ['38%', '66%'],
        center: ['34%', '52%'],
        avoidLabelOverlap: true,
        itemStyle: { borderColor: '#fff', borderWidth: 2 },
        label: { show: false },
        data: topN(data)
      }
    ]
  })
  charts.push(chart)
}

function renderBar(el, data) {
  const chart = echarts.init(el)
  chart.setOption({
    grid: { left: 48, right: 12, top: 18, bottom: 28 },
    tooltip: { trigger: 'axis' },
    xAxis: {
      type: 'category',
      data: data.map((d) => d.hour),
      axisLabel: { fontSize: 10, interval: 2 },
      axisLine: { lineStyle: { color: '#c9d6e3' } }
    },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: '#eef2f7' } }, axisLabel: { fontSize: 10 } },
    series: [
      {
        type: 'bar',
        barWidth: '62%',
        data: data.map((d) => d.count),
        itemStyle: {
          borderRadius: [3, 3, 0, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#2f7bd6' },
            { offset: 1, color: '#8fc3f0' }
          ])
        }
      }
    ]
  })
  charts.push(chart)
}

async function load() {
  overview.value = await api.overview()
  info.value = await api.systemInfo()
  tables.value = (info.value.tables || []).filter((t) => t.name !== 'vessel_dock' || true)

  const types = await api.shipTypes()
  const hours = await api.pointsByHour()
  const sources = await api.sources()

  renderPie(typeChart.value, types.map((d) => ({ name: d.name, value: d.value })), '艘')
  renderBar(hourChart.value, hours.map((d) => ({ hour: d.hour, count: d.count })))
  renderPie(
    sourceChart.value,
    sources.map((d) => ({
      name: d.name === 'KAGGLE_AIS_CSV' ? 'Kaggle 静态档案' : d.name === 'NOAA_AIS' ? 'NOAA 真实 AIS' : d.name,
      value: d.value
    })),
    '艘'
  )
}

const onResize = () => charts.forEach((c) => c.resize())

onMounted(async () => {
  await load()
  window.addEventListener('resize', onResize)
})
onUnmounted(() => window.removeEventListener('resize', onResize))
</script>

<style scoped>
.charts {
  display: grid;
  grid-template-columns: 1.15fr 1.5fr 1fr;
  gap: 14px;
}

.chart {
  height: 250px;
}

.bottom {
  display: flex;
  gap: 14px;
}
</style>
