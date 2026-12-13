<template>
  <div class="ports">
    <div class="ais-card port-list">
      <div class="ais-card-title">港口列表</div>
      <div
        v-for="p in ports"
        :key="p.portId"
        class="port-item"
        :class="{ active: current && current.portId === p.portId }"
        @click="selectPort(p)"
      >
        <div class="port-name">
          <span>{{ p.portName }}</span>
          <el-tag size="small" effect="plain">{{ p.portCode }}</el-tag>
        </div>
        <div class="port-meta">
          <span>{{ p.country }}</span>
          <span>泊位 {{ p.berthCount }} 个 · 占用 {{ p.occupiedCount }} 个</span>
        </div>
      </div>
    </div>

    <div class="right">
      <div class="ais-card">
        <div class="toolbar">
          <div class="ais-card-title" style="margin: 0">
            {{ current ? current.portName : '泊位' }} · 泊位占用
          </div>
          <div class="spacer"></div>
          <el-button type="primary" :icon="Plus" @click="openDock">靠泊登记</el-button>
          <el-button :icon="Refresh" @click="reload">刷新</el-button>
        </div>
        <el-table v-loading="loading" :data="berths" size="default" stripe style="margin-top: 10px">
          <el-table-column prop="berthName" label="泊位" width="120" />
          <el-table-column label="最大靠泊尺度" width="150">
            <template #default="{ row }">{{ row.maxLength }} × {{ row.maxWidth || '-' }} m</template>
          </el-table-column>
          <el-table-column label="占用状态" width="120">
            <template #default="{ row }">
              <el-tag :type="row.calcStatus === 'OCCUPIED' ? 'danger' : 'success'" effect="dark" size="small">
                {{ row.calcStatus === 'OCCUPIED' ? '占用' : '空闲' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="当前船舶" min-width="180">
            <template #default="{ row }">
              <span v-if="row.mmsi">{{ row.mmsi }} · {{ row.shipName || '无船名' }}</span>
              <span v-else class="muted">—</span>
            </template>
          </el-table-column>
          <el-table-column label="进港时间" width="170">
            <template #default="{ row }">{{ row.arrivalTime || '—' }}</template>
          </el-table-column>
          <el-table-column label="操作" width="120" fixed="right">
            <template #default="{ row }">
              <el-button
                v-if="row.calcStatus === 'OCCUPIED'"
                link
                type="danger"
                @click="depart(row)"
              >
                离港登记
              </el-button>
              <span v-else class="muted">可直接靠泊</span>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="ais-card">
        <div class="toolbar">
          <div class="ais-card-title" style="margin: 0">停靠记录</div>
          <div class="spacer"></div>
          <el-radio-group v-model="dockFilter" size="small" @change="loadDocks">
            <el-radio-button label="active">当前在港</el-radio-button>
            <el-radio-button label="all">全部记录</el-radio-button>
          </el-radio-group>
        </div>
        <el-table :data="docks" size="small" stripe style="margin-top: 10px" height="240">
          <el-table-column prop="dockId" label="ID" width="70" />
          <el-table-column prop="mmsi" label="MMSI" width="110" />
          <el-table-column prop="shipName" label="船名" min-width="150" />
          <el-table-column prop="portName" label="港口" width="120" />
          <el-table-column prop="berthName" label="泊位" width="100" />
          <el-table-column prop="arrivalTime" label="进港时间" width="170" />
          <el-table-column label="出港时间" width="170">
            <template #default="{ row }">{{ row.departureTime || '在港' }}</template>
          </el-table-column>
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag size="small" :type="row.dockState === 'IN_PORT' ? 'danger' : 'info'">
                {{ row.dockState === 'IN_PORT' ? '在港' : '已离港' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="dataSource" label="来源" width="90" />
        </el-table>
      </div>

      <div class="ais-card">
        <div class="ais-card-title">演示流程与完整性约束</div>
        <el-steps :active="3" simple style="margin: 4px 0 12px">
          <el-step title="登记靠泊" description="选择船舶与空闲泊位" />
          <el-step title="查询占用" description="泊位状态变为占用" />
          <el-step title="登记离港" description="写入出港时间" />
          <el-step title="查询释放" description="泊位恢复空闲" />
        </el-steps>
        <el-row :gutter="16">
          <el-col :span="12">
            <div class="muted" style="line-height: 1.9">
              同一泊位同一时段不允许重复分配；同一船舶不允许同时停靠两个泊位。<br />
              上述规则由 <b>vessel_dock</b> 上的 BEFORE INSERT/UPDATE 触发器强制，冲突时返回 SQLSTATE 45000。
            </div>
          </el-col>
          <el-col :span="12">
            <div class="muted" style="line-height: 1.9">
              泊位占用状态优先由“未结束的停靠记录”计算，<b>berth.Status</b> 由触发器在同一事务内同步。<br />
              AIS 航速为零不能证明船舶停靠某个泊位，因此靠泊事件为演示/人工登记数据。
            </div>
          </el-col>
        </el-row>
      </div>
    </div>

    <el-dialog v-model="dockVisible" title="靠泊登记" width="560px">
      <el-alert
        type="info"
        :closable="false"
        show-icon
        title="同一泊位同一时段不允许重复分配；同一船舶不允许同时停靠两个泊位。该约束由数据库触发器强制。"
        style="margin-bottom: 14px"
      />
      <el-form ref="dockFormRef" :model="dockForm" :rules="dockRules" label-width="90px">
        <el-form-item label="船舶" prop="mmsi">
          <el-select
            v-model="dockForm.mmsi"
            filterable
            remote
            :remote-method="searchVessel"
            :loading="vesselLoading"
            placeholder="输入 MMSI 或船名搜索"
            style="width: 100%"
          >
            <el-option v-for="v in vesselOptions" :key="v.mmsi" :label="v.label" :value="v.mmsi" />
          </el-select>
        </el-form-item>
        <el-form-item label="泊位" prop="berthId">
          <el-select v-model="dockForm.berthId" placeholder="选择泊位" style="width: 100%">
            <el-option
              v-for="b in berths"
              :key="b.berthId"
              :label="`${b.berthName}（最大 ${b.maxLength}m，${b.calcStatus === 'OCCUPIED' ? '占用中' : '空闲'}）`"
              :value="b.berthId"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="进港时间" prop="arrivalTime">
          <el-date-picker
            v-model="dockForm.arrivalTime"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="dockForm.note" maxlength="100" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dockVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitDock">确认靠泊</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { api } from '../api'

const ports = ref([])
const current = ref(null)
const berths = ref([])
const docks = ref([])
const dockFilter = ref('active')
const loading = ref(false)

const dockVisible = ref(false)
const saving = ref(false)
const dockFormRef = ref(null)
const vesselOptions = ref([])
const vesselLoading = ref(false)
const dockForm = reactive({ mmsi: '', berthId: null, arrivalTime: '', note: '' })
const dockRules = {
  mmsi: [{ required: true, message: '请选择船舶', trigger: 'change' }],
  berthId: [{ required: true, message: '请选择泊位', trigger: 'change' }]
}

async function loadPorts() {
  ports.value = await api.ports()
  if (!current.value && ports.value.length) {
    // 默认选中第一个“有占用”的港口，便于直接看到在港船舶
    current.value = ports.value.find((p) => p.occupiedCount > 0) || ports.value[0]
  }
  const same = ports.value.find((p) => p.portId === current.value?.portId)
  if (same) current.value = same
}

async function loadBerths() {
  if (!current.value) return
  loading.value = true
  try {
    berths.value = await api.berths(current.value.portId)
  } finally {
    loading.value = false
  }
}

async function loadDocks() {
  docks.value = await api.docks({
    active: dockFilter.value === 'active' ? true : undefined,
    limit: 50
  })
}

async function reload() {
  await loadPorts()
  await loadBerths()
  await loadDocks()
}

function selectPort(p) {
  current.value = p
  loadBerths()
}

async function searchVessel(kw) {
  if (!kw) return
  vesselLoading.value = true
  try {
    const data = await api.vesselPage({ keyword: kw, page: 1, size: 20 })
    vesselOptions.value = data.list.map((v) => ({
      mmsi: v.mmsi,
      label: `${v.mmsi} · ${v.shipName || '无船名'} · ${v.shipType || '未知'}${v.length ? ' · ' + v.length + 'm' : ''}`
    }))
  } finally {
    vesselLoading.value = false
  }
}

function openDock() {
  if (!current.value) return
  Object.assign(dockForm, {
    mmsi: '',
    berthId: null,
    arrivalTime: dayjs().format('YYYY-MM-DD HH:mm:ss'),
    note: ''
  })
  vesselOptions.value = []
  dockVisible.value = true
}

async function submitDock() {
  await dockFormRef.value.validate()
  saving.value = true
  try {
    await api.dock(dockForm)
    ElMessage.success('靠泊登记成功')
    dockVisible.value = false
    await reload()
  } finally {
    saving.value = false
  }
}

async function depart(row) {
  try {
    await ElMessageBox.confirm(
      `确认 ${row.mmsi} 在 ${row.portName} ${row.berthName} 离港？离港后泊位将释放。`,
      '离港确认',
      { type: 'warning' }
    )
  } catch {
    return
  }
  await api.depart(row.dockId)
  ElMessage.success('离港登记成功，泊位已释放')
  await reload()
}

onMounted(reload)
</script>

<style scoped>
.ports {
  display: flex;
  gap: 14px;
  align-items: flex-start;
}

.port-list {
  flex: 0 0 300px;
}

.port-item {
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid #e8eef5;
  margin-bottom: 8px;
  cursor: pointer;
  transition: all 0.15s;
}

.port-item:hover {
  border-color: #b9d4f2;
  background: #f7fbff;
}

.port-item.active {
  border-color: #2f7bd6;
  background: #eef6ff;
}

.port-name {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  font-size: 14px;
}

.port-meta {
  display: flex;
  justify-content: space-between;
  margin-top: 4px;
  font-size: 12px;
  color: var(--ais-muted);
}

.right {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
</style>
