<template>
  <div class="page">
    <div class="ais-card">
      <div class="toolbar">
        <el-input v-model="query.mmsi" placeholder="MMSI（支持前缀）" clearable style="width: 190px" @keyup.enter="search" />
        <el-select v-model="query.shipType" placeholder="全部船型" clearable style="width: 160px">
          <el-option v-for="t in types" :key="t" :label="t" :value="t" />
        </el-select>
        <el-input v-model="query.keyword" placeholder="船名关键词" clearable style="width: 180px" @keyup.enter="search" />
        <el-button type="primary" :icon="Search" @click="search">查询</el-button>
        <el-button :icon="Refresh" @click="reset">重置</el-button>
        <div class="spacer"></div>
        <span class="muted">共 {{ total }} 条档案</span>
        <el-button type="success" :icon="Plus" @click="openCreate">新增船舶</el-button>
      </div>
    </div>

    <div class="ais-card">
      <el-table v-loading="loading" :data="rows" stripe size="default" height="calc(100vh - 320px)">
        <el-table-column prop="mmsi" label="MMSI" width="120" />
        <el-table-column label="船名" min-width="170">
          <template #default="{ row }">
            <span v-if="row.shipName">{{ row.shipName }}</span>
            <span v-else class="muted">（无来源，保持为空）</span>
          </template>
        </el-table-column>
        <el-table-column prop="shipType" label="船型" width="120" />
        <el-table-column label="长 × 宽 (m)" width="140">
          <template #default="{ row }">
            {{ row.length ?? '-' }} × {{ row.width ?? '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="imo" label="IMO" width="130" />
        <el-table-column label="数据来源" width="140">
          <template #default="{ row }">
            <el-tag size="small" :type="row.dataSource === 'NOAA_AIS' ? 'success' : row.dataSource === 'MANUAL' ? 'warning' : 'info'">
              {{ sourceLabel(row.dataSource) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="档案质量" width="110">
          <template #default="{ row }">
            <el-tag size="small" :type="row.quality === 'CONFLICT' ? 'danger' : row.quality === 'CONFIRMED' ? 'success' : 'info'" effect="plain">
              {{ qualityLabel(row.quality) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="trackCount" label="轨迹点" width="90" align="right" />
        <el-table-column label="操作" width="190" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openDetail(row)">详情</el-button>
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="display: flex; justify-content: flex-end; margin-top: 12px">
        <el-pagination
          v-model:current-page="query.page"
          v-model:page-size="query.size"
          :page-sizes="[10, 20, 50]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="load"
          @current-change="load"
        />
      </div>
    </div>

    <el-drawer v-model="detailVisible" title="船舶档案详情" size="420px">
      <el-descriptions v-if="detail" :column="1" border>
        <el-descriptions-item label="MMSI">{{ detail.mmsi }}</el-descriptions-item>
        <el-descriptions-item label="船名">{{ detail.shipName || '—' }}</el-descriptions-item>
        <el-descriptions-item label="IMO">{{ detail.imo || '—' }}</el-descriptions-item>
        <el-descriptions-item label="呼号">{{ detail.callSign || '—' }}</el-descriptions-item>
        <el-descriptions-item label="船型">{{ detail.shipType || '—' }}</el-descriptions-item>
        <el-descriptions-item label="船长 / 船宽">{{ detail.length ?? '—' }} / {{ detail.width ?? '—' }} m</el-descriptions-item>
        <el-descriptions-item label="吃水">{{ detail.draft ?? '—' }} m</el-descriptions-item>
        <el-descriptions-item label="数据来源">{{ sourceLabel(detail.dataSource) }}</el-descriptions-item>
        <el-descriptions-item label="档案质量">{{ qualityLabel(detail.quality) }}</el-descriptions-item>
        <el-descriptions-item label="关联轨迹点">{{ detail.trackCount ?? 0 }} 条</el-descriptions-item>
        <el-descriptions-item label="关联停靠记录">{{ detail.dockCount ?? 0 }} 条</el-descriptions-item>
        <el-descriptions-item label="备注">{{ detail.remark || '—' }}</el-descriptions-item>
      </el-descriptions>
      <el-alert
        v-if="detail && (detail.trackCount > 0 || detail.dockCount > 0)"
        style="margin-top: 14px"
        type="warning"
        :closable="false"
        title="该船舶存在关联记录，删除将被外键约束拒绝"
      />
    </el-drawer>

    <el-dialog v-model="formVisible" :title="formMode === 'create' ? '新增船舶档案' : '编辑船舶档案'" width="560px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="MMSI" prop="mmsi">
          <el-input v-model="form.mmsi" :disabled="formMode === 'edit'" maxlength="9" placeholder="9 位数字" />
        </el-form-item>
        <el-form-item label="船名" prop="shipName">
          <el-input v-model="form.shipName" maxlength="64" />
        </el-form-item>
        <el-form-item label="IMO" prop="imo">
          <el-input v-model="form.imo" maxlength="10" />
        </el-form-item>
        <el-form-item label="呼号" prop="callSign">
          <el-input v-model="form.callSign" maxlength="16" />
        </el-form-item>
        <el-form-item label="船型" prop="shipType">
          <el-select v-model="form.shipType" allow-create filterable clearable style="width: 100%">
            <el-option v-for="t in types" :key="t" :label="t" :value="t" />
          </el-select>
        </el-form-item>
        <el-form-item label="船长(m)" prop="length">
          <el-input-number v-model="form.length" :min="0.1" :max="500" :precision="2" style="width: 180px" />
        </el-form-item>
        <el-form-item label="船宽(m)" prop="width">
          <el-input-number v-model="form.width" :min="0.1" :max="100" :precision="2" style="width: 180px" />
        </el-form-item>
        <el-form-item label="吃水(m)" prop="draft">
          <el-input-number v-model="form.draft" :min="0" :max="40" :precision="2" style="width: 180px" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, Search } from '@element-plus/icons-vue'
import { api } from '../api'

const route = useRoute()

const query = reactive({ page: 1, size: 10, mmsi: '', shipType: '', keyword: '' })
const rows = ref([])
const total = ref(0)
const types = ref([])
const loading = ref(false)

const detailVisible = ref(false)
const detail = ref(null)

const formVisible = ref(false)
const formMode = ref('create')
const formRef = ref(null)
const saving = ref(false)
const form = reactive({ mmsi: '', shipName: '', imo: '', callSign: '', shipType: '', length: null, width: null, draft: null })

const rules = {
  mmsi: [
    { required: true, message: '请输入 MMSI', trigger: 'blur' },
    { pattern: /^[0-9]{9}$/, message: 'MMSI 必须为 9 位数字', trigger: 'blur' }
  ]
}

const sourceLabel = (s) =>
  ({ NOAA_AIS: 'NOAA 真实 AIS', KAGGLE_AIS_CSV: 'Kaggle 静态档案', MANUAL: '人工录入' }[s] || s || '—')
const qualityLabel = (q) => ({ CONFIRMED: '已确认', PROVISIONAL: '暂定', CONFLICT: '存在冲突' }[q] || q || '—')

async function load() {
  loading.value = true
  try {
    const data = await api.vesselPage(query)
    rows.value = data.list
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function search() {
  query.page = 1
  load()
}

function reset() {
  Object.assign(query, { page: 1, mmsi: '', shipType: '', keyword: '' })
  load()
}

async function openDetail(row) {
  detail.value = await api.vesselDetail(row.mmsi)
  detailVisible.value = true
}

function openCreate() {
  formMode.value = 'create'
  Object.assign(form, { mmsi: '', shipName: '', imo: '', callSign: '', shipType: '', length: null, width: null, draft: null })
  formVisible.value = true
}

function openEdit(row) {
  formMode.value = 'edit'
  Object.assign(form, {
    mmsi: row.mmsi,
    shipName: row.shipName || '',
    imo: row.imo || '',
    callSign: row.callSign || '',
    shipType: row.shipType || '',
    length: row.length ? Number(row.length) : null,
    width: row.width ? Number(row.width) : null,
    draft: row.draft ? Number(row.draft) : null
  })
  formVisible.value = true
}

async function submitForm() {
  await formRef.value.validate()
  saving.value = true
  try {
    if (formMode.value === 'create') {
      await api.vesselCreate(form)
    } else {
      await api.vesselUpdate(form.mmsi, form)
    }
    ElMessage.success('保存成功，已写入数据库')
    formVisible.value = false
    await load()
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(
      `确认删除船舶 ${row.mmsi}（${row.shipName || '无船名'}）？存在轨迹或停靠记录时数据库会拒绝删除。`,
      '删除确认',
      { type: 'warning' }
    )
  } catch {
    return
  }
  try {
    await api.vesselDelete(row.mmsi)
    ElMessage.success('删除成功')
    await load()
  } catch (e) {
    /* 错误信息已由拦截器提示 */
  }
}

onMounted(async () => {
  types.value = await api.vesselTypes()
  await load()
  // 支持 URL 直达档案详情： #/vessels?mmsi=366629000
  if (route.query.mmsi) {
    await openDetail({ mmsi: String(route.query.mmsi) })
  }
})
</script>
