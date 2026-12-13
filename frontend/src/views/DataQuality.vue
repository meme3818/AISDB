<template>
  <div class="page">
    <div class="ais-card">
      <div class="ais-card-title">导入批次与幂等控制</div>
      <el-table :data="batches" size="small" stripe>
        <el-table-column prop="batchId" label="批次" width="70" />
        <el-table-column prop="batchName" label="批次名称" min-width="180" />
        <el-table-column prop="sourceFile" label="来源文件" min-width="220" show-overflow-tooltip />
        <el-table-column label="SHA-256" width="150">
          <template #default="{ row }">
            <el-tooltip :content="row.fileSha256" placement="top">
              <span class="mono">{{ row.fileSha256.slice(0, 12) }}…</span>
            </el-tooltip>
          </template>
        </el-table-column>
        <el-table-column prop="totalRows" label="输入" width="90" align="right" />
        <el-table-column prop="successRows" label="成功" width="90" align="right" />
        <el-table-column prop="rejectedRows" label="拒绝" width="80" align="right" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="row.status === 'SUCCESS' ? 'success' : 'warning'">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="importedAt" label="导入时间" width="160" />
      </el-table>
      <div class="muted" style="margin-top: 8px">
        同一来源文件（SHA-256 相同）再次导入时会被识别并跳过，不会无提示地重复追加。
      </div>
    </div>

    <div class="row2">
      <div class="ais-card" style="flex: 0 0 360px">
        <div class="ais-card-title">质量问题类型</div>
        <div class="issues">
          <div v-for="t in issueTypes" :key="t.name" class="issue-item" @click="filterIssue(t.name)">
            <div class="issue-name">{{ issueLabel(t.name) }}</div>
            <div class="issue-value">{{ t.value }}</div>
          </div>
        </div>
        <el-divider />
        <div class="ais-card-title">数据表规模</div>
        <div class="table-rows">
          <div v-for="t in tables" :key="t.name" class="table-row">
            <span>{{ t.name }}</span>
            <b>{{ Number(t.rows).toLocaleString('en-US') }}</b>
          </div>
        </div>
      </div>

      <div class="ais-card" style="flex: 1; min-width: 0">
        <div class="toolbar">
          <div class="ais-card-title" style="margin: 0">质量问题清单</div>
          <el-select v-model="issueType" clearable placeholder="全部类型" style="width: 180px" size="small" @change="loadIssues">
            <el-option v-for="t in issueTypes" :key="t.name" :label="issueLabel(t.name)" :value="t.name" />
          </el-select>
          <div class="spacer"></div>
          <span class="muted">共 {{ issueTotal }} 条</span>
        </div>
        <el-table :data="issues" size="small" stripe height="300" style="margin-top: 10px">
          <el-table-column prop="mmsi" label="MMSI" width="110" />
          <el-table-column label="类型" width="110">
            <template #default="{ row }">
              <el-tag size="small" effect="plain">{{ issueLabel(row.issueType) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="fieldName" label="字段" width="90" />
          <el-table-column prop="detail" label="说明" min-width="260" show-overflow-tooltip />
          <el-table-column prop="sourceFile" label="来源" width="150" show-overflow-tooltip />
        </el-table>
        <div style="display: flex; justify-content: flex-end; margin-top: 10px">
          <el-pagination
            v-model:current-page="issuePage"
            :page-size="20"
            :total="issueTotal"
            layout="prev, pager, next"
            @current-change="loadIssues"
          />
        </div>
      </div>
    </div>

    <div class="ais-card">
      <div class="ais-card-title">被拒绝的原始行（可追溯到来源行号）</div>
      <el-table :data="rejects" size="small" stripe height="160">
        <el-table-column prop="sourceLine" label="来源行号" width="100" />
        <el-table-column prop="rawContent" label="原始内容" min-width="360" show-overflow-tooltip />
        <el-table-column prop="reason" label="拒绝原因" min-width="240" />
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api'

const batches = ref([])
const issueTypes = ref([])
const issues = ref([])
const issueTotal = ref(0)
const issueType = ref('')
const issuePage = ref(1)
const rejects = ref([])
const tables = ref([])

const issueLabel = (t) =>
  ({
    STATIC_CONFLICT: '静态属性冲突',
    DUPLICATE_ROW: '重复字段组合',
    INVALID_MMSI: '非法 MMSI',
    SOURCE_CONFLICT: '多源并存'
  }[t] || t)

async function loadIssues() {
  const data = await api.issues({ type: issueType.value, page: issuePage.value, size: 20 })
  issues.value = data.list
  issueTotal.value = data.total
}

function filterIssue(t) {
  issueType.value = issueType.value === t ? '' : t
  issuePage.value = 1
  loadIssues()
}

onMounted(async () => {
  batches.value = await api.batches()
  issueTypes.value = await api.issueTypes()
  rejects.value = await api.rejects(20)
  const info = await api.systemInfo()
  tables.value = info.tables
  await loadIssues()
})
</script>

<style scoped>
.row2 {
  display: flex;
  gap: 14px;
  align-items: stretch;
}

.issues {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.issue-item {
  border: 1px solid #e8eef5;
  border-radius: 8px;
  padding: 8px 10px;
  cursor: pointer;
}

.issue-item:hover {
  border-color: #2f7bd6;
}

.issue-name {
  font-size: 12px;
  color: var(--ais-muted);
}

.issue-value {
  font-size: 20px;
  font-weight: 700;
  margin-top: 2px;
}

.table-rows {
  font-size: 12px;
}

.table-row {
  display: flex;
  justify-content: space-between;
  padding: 4px 0;
  border-bottom: 1px dashed #eef2f7;
}

.mono {
  font-family: Consolas, 'Courier New', monospace;
  font-size: 12px;
}
</style>
