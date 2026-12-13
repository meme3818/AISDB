<template>
  <div class="page">
    <div class="ais-card">
      <div class="toolbar">
        <el-select
          v-model="form.mmsi"
          filterable
          remote
          clearable
          :remote-method="searchVessel"
          :loading="vesselLoading"
          placeholder="选择船舶（MMSI / 船名）"
          style="width: 280px"
          @change="onVesselChange"
        >
          <el-option v-for="v in vesselOptions" :key="v.mmsi" :label="v.label" :value="v.mmsi" />
        </el-select>
        <el-date-picker
          v-model="form.start"
          type="datetime"
          value-format="YYYY-MM-DD HH:mm:ss"
          placeholder="开始时间"
          style="width: 190px"
        />
        <span class="muted">至</span>
        <el-date-picker
          v-model="form.end"
          type="datetime"
          value-format="YYYY-MM-DD HH:mm:ss"
          placeholder="结束时间"
          style="width: 190px"
        />
        <el-button type="primary" :icon="Search" :loading="loading" @click="query">查询轨迹</el-button>
        <el-button-group>
          <el-button size="small" @click="quick('day')">全天</el-button>
          <el-button size="small" @click="quick('am')">上午</el-button>
          <el-button size="small" @click="quick('pm')">下午</el-button>
        </el-button-group>
        <div class="spacer"></div>
        <span class="muted">分段阈值：时间间隔 &gt; 30 分钟或位置跳变 &gt; 100 km</span>
      </div>
    </div>

    <div class="stat-grid" style="grid-template-columns: repeat(6, minmax(0, 1fr))">
      <div class="stat-card">
        <div class="label">轨迹点</div>
        <div class="value">{{ track.pointCount ?? 0 }}<span class="unit">条</span></div>
      </div>
      <div class="stat-card" style="border-left-color: #1fb6c1">
        <div class="label">轨迹分段</div>
        <div class="value">{{ track.segmentCount ?? 0 }}<span class="unit">段</span></div>
      </div>
      <div class="stat-card" style="border-left-color: #67c23a">
        <div class="label">累计里程</div>
        <div class="value">{{ track.distanceKm ?? 0 }}<span class="unit">km</span></div>
      </div>
      <div class="stat-card" style="border-left-color: #e6a23c">
        <div class="label">平均航速</div>
        <div class="value">{{ track.avgSog ?? 0 }}<span class="unit">kn</span></div>
      </div>
      <div class="stat-card" style="border-left-color: #f56c6c">
        <div class="label">最大航速</div>
        <div class="value">{{ track.maxSog ?? 0 }}<span class="unit">kn</span></div>
      </div>
      <div class="stat-card" style="border-left-color: #909399">
        <div class="label">持续时间</div>
        <div class="value">{{ durationText }}</div>
      </div>
    </div>

    <el-alert v-if="track.warning" :title="track.warning" type="warning" show-icon :closable="false" />

    <div class="map-row">
      <div class="ais-card map-card">
        <div class="ais-card-title">
          轨迹地图
          <el-tag size="small" type="success" effect="plain" style="margin-left: 8px">真实 AIS 数据</el-tag>
          <span class="muted" style="margin-left: auto; font-weight: 400">{{ track.shipName || '—' }} / {{ form.mmsi || '—' }}</span>
        </div>
        <div class="map-wrap">
          <div ref="mapEl" class="map"></div>
          <div class="map-legend">
            <div class="row"><span class="dot" style="background: #67c23a"></span>0–3 kn</div>
            <div class="row"><span class="dot" style="background: #409eff"></span>3–8 kn</div>
            <div class="row"><span class="dot" style="background: #e6a23c"></span>8–15 kn</div>
            <div class="row"><span class="dot" style="background: #f56c6c"></span>&gt;15 kn</div>
            <div class="row"><span class="dot" style="background: #fff; border: 2px solid #67c23a"></span>起点</div>
            <div class="row"><span class="dot" style="background: #fff; border: 2px solid #f56c6c"></span>终点</div>
          </div>
        </div>
      </div>

      <div class="ais-card" style="flex: 0 0 340px; display: flex; flex-direction: column">
        <div class="ais-card-title">点位列表（前 300 条）</div>
        <el-table :data="track.points ? track.points.slice(0, 300) : []" size="small" height="470" stripe>
          <el-table-column prop="ts" label="时间 (UTC)" width="150" />
          <el-table-column label="航速" width="70" align="right">
            <template #default="{ row }">{{ row.sog ?? '-' }}</template>
          </el-table-column>
          <el-table-column label="航向" width="70" align="right">
            <template #default="{ row }">{{ row.cog ?? '-' }}</template>
          </el-table-column>
          <el-table-column label="经度 / 纬度" min-width="150">
            <template #default="{ row }">{{ Number(row.longitude).toFixed(4) }}, {{ Number(row.latitude).toFixed(4) }}</template>
          </el-table-column>
        </el-table>
        <div class="muted" style="margin-top: 8px; line-height: 1.6">
          数据来源：{{ track.source || '—' }}<br />
          页面标记：{{ track.simulated ? '模拟数据' : '真实数据' }} · 时间基准 UTC
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { Search } from '@element-plus/icons-vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { api } from '../api'

const route = useRoute()

const form = reactive({ mmsi: '', start: '2023-06-01 00:00:00', end: '2023-06-01 23:59:59' })
const track = ref({})
const loading = ref(false)
const vesselOptions = ref([])
const vesselLoading = ref(false)
const mapEl = ref(null)

let map = null
const layer = L.layerGroup()

const durationText = computed(() => {
  const m = track.value.durationMinutes
  if (m === null || m === undefined) return '-'
  const h = Math.floor(m / 60)
  const mm = m % 60
  return h > 0 ? `${h}h${mm}m` : `${mm}m`
})

function speedColor(sog) {
  const s = Number(sog ?? 0)
  if (s < 3) return '#67c23a'
  if (s < 8) return '#409eff'
  if (s < 15) return '#e6a23c'
  return '#f56c6c'
}

function ensureMap() {
  if (map) return
  map = L.map(mapEl.value, { zoomControl: true, attributionControl: true }).setView([33.72, -118.2], 10)
  L.tileLayer('/tiles/{z}/{x}/{y}.png', {
    minZoom: 8,
    maxZoom: 14,
    maxNativeZoom: 12,
    attribution: '底图 &copy; OpenStreetMap contributors'
  }).addTo(map)
  layer.addTo(map)
}

async function loadPorts() {
  const ports = await api.ports()
  ports.forEach((p) => {
    if (p.latitude && p.longitude) {
      L.circleMarker([Number(p.latitude), Number(p.longitude)], {
        radius: 6,
        color: '#0b1f33',
        weight: 2,
        fillColor: '#ffffff',
        fillOpacity: 1
      })
        .bindTooltip(`${p.portName} (${p.portCode})`, { direction: 'top' })
        .addTo(layer)
    }
  })
}

function drawTrack() {
  ensureMap()
  layer.clearLayers()
  loadPorts()
  const pts = track.value.points || []
  if (!pts.length) return

  const coords = pts.map((p) => [Number(p.latitude), Number(p.longitude)])
  const segments = track.value.segments || [[0, pts.length - 1]]

  segments.forEach((seg) => {
    const [a, b] = seg
    if (b > a) {
      L.polyline(coords.slice(a, b + 1), {
        color: '#2f7bd6',
        weight: 3,
        opacity: 0.85,
        lineJoin: 'round'
      }).addTo(layer)
    }
  })

  pts.forEach((p, i) => {
    L.circleMarker(coords[i], {
      radius: 3,
      color: '#ffffff',
      weight: 1,
      fillColor: speedColor(p.sog),
      fillOpacity: 0.95
    })
      .bindPopup(
        `<b>${p.ts}</b><br/>经纬度：${Number(p.longitude).toFixed(5)}, ${Number(p.latitude).toFixed(5)}<br/>` +
          `航速：${p.sog ?? '-'} kn<br/>航向：${p.cog ?? '-'}°<br/>状态：${p.navStatus || '-'}`
      )
      .addTo(layer)
  })

  L.circleMarker(coords[0], { radius: 7, color: '#67c23a', weight: 3, fillColor: '#ffffff', fillOpacity: 1 })
    .bindTooltip('起点 ' + pts[0].ts, { permanent: false })
    .addTo(layer)
  L.circleMarker(coords[coords.length - 1], { radius: 7, color: '#f56c6c', weight: 3, fillColor: '#ffffff', fillOpacity: 1 })
    .bindTooltip('终点 ' + pts[pts.length - 1].ts, { permanent: false })
    .addTo(layer)

  map.fitBounds(L.latLngBounds(coords).pad(0.15), { maxZoom: 12 })
}

async function query() {
  if (!form.mmsi) {
    return
  }
  loading.value = true
  try {
    track.value = await api.track({
      mmsi: form.mmsi,
      start: form.start,
      end: form.end,
      gapMinutes: 30,
      maxJumpKm: 100
    })
    await nextTick()
    drawTrack()
  } finally {
    loading.value = false
  }
}

function quick(kind) {
  const day = (form.start || '2023-06-01').slice(0, 10)
  if (kind === 'day') {
    form.start = `${day} 00:00:00`
    form.end = `${day} 23:59:59`
  } else if (kind === 'am') {
    form.start = `${day} 00:00:00`
    form.end = `${day} 12:00:00`
  } else {
    form.start = `${day} 12:00:00`
    form.end = `${day} 23:59:59`
  }
  query()
}

async function searchVessel(kw) {
  vesselLoading.value = true
  try {
    if (!kw) {
      return
    }
    const data = await api.vesselPage({ keyword: kw, page: 1, size: 20 })
    vesselOptions.value = data.list.map((v) => ({
      mmsi: v.mmsi,
      label: `${v.mmsi} · ${v.shipName || '无船名'} · ${v.shipType || '未知船型'}${v.trackCount ? ' · ' + v.trackCount + ' 点' : ''}`
    }))
  } finally {
    vesselLoading.value = false
  }
}

function onVesselChange() {
  query()
}

onMounted(async () => {
  const top = await api.topVessels(40)
  vesselOptions.value = top.map((v) => ({
    mmsi: v.mmsi,
    label: `${v.mmsi} · ${v.shipName || '无船名'} · ${v.shipType || '未知'} · ${v.pointCount} 点`
  }))
  // 支持通过 URL 直达某艘船： #/track?mmsi=366629000&start=2023-06-01 00:00:00
  if (route.query.mmsi) {
    form.mmsi = String(route.query.mmsi)
    if (route.query.start) form.start = String(route.query.start)
    if (route.query.end) form.end = String(route.query.end)
    if (!vesselOptions.value.some((v) => v.mmsi === form.mmsi)) {
      const data = await api.vesselDetail(form.mmsi)
      vesselOptions.value.unshift({
        mmsi: data.mmsi,
        label: `${data.mmsi} · ${data.shipName || '无船名'} · ${data.shipType || '未知'} · ${data.trackCount || 0} 点`
      })
    }
  } else if (top.length) {
    form.mmsi = top[0].mmsi
  }
  await nextTick()
  ensureMap()
  if (form.mmsi) {
    await query()
  }
})

onUnmounted(() => {
  if (map) {
    map.remove()
    map = null
  }
})
</script>

<style scoped>
.map-row {
  display: flex;
  gap: 14px;
}

.map-card {
  flex: 1;
  min-width: 0;
}

.map-wrap {
  position: relative;
}

.map {
  height: 500px;
  border-radius: 8px;
  overflow: hidden;
  background: #dfe9f3;
}
</style>
