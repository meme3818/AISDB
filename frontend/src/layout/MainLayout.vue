<template>
  <div class="layout">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">AIS</div>
        <div class="brand-text">
          <div class="brand-title">船舶轨迹监管</div>
          <div class="brand-sub">Trajectory &amp; Port</div>
        </div>
      </div>

      <el-menu
        :default-active="$route.path"
        router
        class="side-menu"
        background-color="transparent"
        text-color="#b7c7d9"
        active-text-color="#ffffff"
      >
        <el-menu-item index="/dashboard">
          <el-icon><DataLine /></el-icon>
          <span>数据概览</span>
        </el-menu-item>
        <el-menu-item index="/vessels">
          <el-icon><Ship /></el-icon>
          <span>船舶档案</span>
        </el-menu-item>
        <el-menu-item index="/track">
          <el-icon><Location /></el-icon>
          <span>轨迹查询</span>
        </el-menu-item>
        <el-menu-item index="/ports">
          <el-icon><OfficeBuilding /></el-icon>
          <span>港口泊位</span>
        </el-menu-item>
        <el-menu-item index="/data">
          <el-icon><DocumentChecked /></el-icon>
          <span>数据质量</span>
        </el-menu-item>
      </el-menu>

      <div class="side-foot">
        <div>MySQL 8.0 · Spring Boot 3</div>
        <div>Vue 3 · MyBatis</div>
      </div>
    </aside>

    <div class="main">
      <header class="topbar">
        <div>
          <div class="page-title">{{ $route.meta.title }}</div>
          <div class="page-sub">{{ $route.meta.subtitle }}</div>
        </div>
        <div class="spacer"></div>
        <el-tag type="success" effect="plain" round>
          真实 AIS 轨迹 · NOAA 2023-06-01 (UTC)
        </el-tag>
        <el-tag type="warning" effect="plain" round>港口/泊位为演示数据</el-tag>
        <span class="clock">{{ clock }}</span>
      </header>

      <main class="content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import dayjs from 'dayjs'

const clock = ref(dayjs().format('YYYY-MM-DD HH:mm:ss'))
let timer = null

onMounted(() => {
  timer = setInterval(() => {
    clock.value = dayjs().format('YYYY-MM-DD HH:mm:ss')
  }, 1000)
})
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.layout {
  display: flex;
  height: 100%;
  overflow: hidden;
}

.sidebar {
  width: 226px;
  flex: 0 0 226px;
  background: linear-gradient(180deg, #0b1f33 0%, #12304d 100%);
  display: flex;
  flex-direction: column;
  color: #fff;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 20px 18px 18px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.brand-mark {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  background: linear-gradient(135deg, #2f7bd6, #1fb6c1);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  letter-spacing: 0.5px;
}

.brand-title {
  font-size: 15px;
  font-weight: 600;
}

.brand-sub {
  font-size: 11px;
  color: #8ba6c1;
  letter-spacing: 0.6px;
}

.side-menu {
  border-right: none;
  margin-top: 10px;
}

.side-menu .el-menu-item {
  height: 46px;
  margin: 4px 10px;
  border-radius: 8px;
}

.side-menu .el-menu-item.is-active {
  background: linear-gradient(90deg, rgba(47, 123, 214, 0.95), rgba(31, 182, 193, 0.75)) !important;
}

.side-menu .el-menu-item:hover {
  background: rgba(255, 255, 255, 0.06) !important;
}

.side-foot {
  margin-top: auto;
  padding: 16px 18px;
  font-size: 11px;
  line-height: 1.8;
  color: #6e88a3;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
}

.main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: var(--ais-bg);
}

.topbar {
  height: 68px;
  flex: 0 0 68px;
  background: #fff;
  border-bottom: 1px solid #e6ecf3;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 20px;
}

.page-title {
  font-size: 17px;
  font-weight: 600;
}

.page-sub {
  font-size: 12px;
  color: var(--ais-muted);
  margin-top: 2px;
}

.clock {
  font-size: 12px;
  color: var(--ais-muted);
  font-variant-numeric: tabular-nums;
  margin-left: 6px;
}

.content {
  flex: 1;
  overflow: auto;
  padding: 16px 20px 24px;
}
</style>
