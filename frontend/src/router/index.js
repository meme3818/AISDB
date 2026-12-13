import { createRouter, createWebHashHistory } from 'vue-router'
import MainLayout from '../layout/MainLayout.vue'
import Dashboard from '../views/Dashboard.vue'
import Vessels from '../views/Vessels.vue'
import Track from '../views/Track.vue'
import Ports from '../views/Ports.vue'
import DataQuality from '../views/DataQuality.vue'

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    {
      path: '/',
      component: MainLayout,
      redirect: '/dashboard',
      children: [
        { path: 'dashboard', component: Dashboard, meta: { title: '数据概览', subtitle: '数据库聚合结果与数据口径' } },
        { path: 'vessels', component: Vessels, meta: { title: '船舶档案', subtitle: '查询、筛选、详情与维护' } },
        { path: 'track', component: Track, meta: { title: '轨迹查询', subtitle: '按船舶与时间范围查看真实 AIS 轨迹' } },
        { path: 'ports', component: Ports, meta: { title: '港口泊位', subtitle: '靠泊登记、占用查询与离港登记' } },
        { path: 'data', component: DataQuality, meta: { title: '数据质量', subtitle: '导入批次、冲突清单与拒绝记录' } }
      ]
    }
  ]
})

export default router
