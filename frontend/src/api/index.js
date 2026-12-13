import axios from 'axios'
import { ElMessage } from 'element-plus'

const http = axios.create({ baseURL: '/api', timeout: 30000 })

http.interceptors.response.use(
  (resp) => {
    const body = resp.data
    if (body && typeof body.code !== 'undefined') {
      if (body.code === 0) return body.data
      ElMessage.error(body.message || '请求失败')
      return Promise.reject(new Error(body.message || '请求失败'))
    }
    return body
  },
  (err) => {
    const msg = err.response?.data?.message || err.message || '网络错误'
    ElMessage.error(msg)
    return Promise.reject(err)
  }
)

export const api = {
  // 船舶
  vesselPage: (params) => http.get('/vessels', { params }),
  vesselDetail: (mmsi) => http.get(`/vessels/${mmsi}`),
  vesselTypes: () => http.get('/vessels/types'),
  vesselCreate: (data) => http.post('/vessels', data),
  vesselUpdate: (mmsi, data) => http.put(`/vessels/${mmsi}`, data),
  vesselDelete: (mmsi) => http.delete(`/vessels/${mmsi}`),
  // 轨迹
  track: (params) => http.get('/tracks', { params }),
  topVessels: (limit = 60) => http.get('/tracks/top-vessels', { params: { limit } }),
  trackRange: (mmsi) => http.get('/tracks/range', { params: { mmsi } }),
  // 港口泊位
  ports: () => http.get('/ports'),
  berths: (portId) => http.get(`/ports/${portId}/berths`),
  allBerths: () => http.get('/berths'),
  docks: (params) => http.get('/docks', { params }),
  dock: (data) => http.post('/docks', data),
  depart: (dockId) => http.post(`/docks/${dockId}/departure`),
  // 统计
  overview: () => http.get('/stats/overview'),
  shipTypes: () => http.get('/stats/ship-types'),
  sources: () => http.get('/stats/sources'),
  pointsByHour: () => http.get('/stats/points-by-hour'),
  systemInfo: () => http.get('/system/info'),
  // 数据质量
  batches: () => http.get('/admin/batches'),
  issues: (params) => http.get('/admin/issues', { params }),
  issueTypes: () => http.get('/admin/issue-types'),
  rejects: (limit = 20) => http.get('/admin/rejects', { params: { limit } })
}
