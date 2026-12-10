<template>
  <div class="repair-order">
    <!-- 搜索栏 -->
    <el-form :inline="true" class="search-bar">
      <el-form-item label="名称">
        <el-input
          v-model="query.name"
          placeholder="工单名称"
          clearable
          style="width: 160px"
          @keyup.enter="handleSearch"
        />
      </el-form-item>
      <el-form-item label="编码">
        <el-input
          v-model="query.code"
          placeholder="工单编码"
          clearable
          style="width: 150px"
          @keyup.enter="handleSearch"
        />
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="query.status" placeholder="全部" clearable style="width: 130px">
          <el-option v-for="(label, val) in statusOptions" :key="val" :label="label" :value="val" />
        </el-select>
      </el-form-item>
      <el-form-item label="班组">
        <el-select v-model="query.workteam_id" placeholder="全部" clearable filterable style="width: 150px">
          <el-option v-for="wt in workteamOptions" :key="wt.id" :label="wt.name" :value="wt.id" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
        <el-button :icon="Refresh" @click="handleReset">重置</el-button>
      </el-form-item>
    </el-form>

    <!-- 工单列表 -->
    <el-table v-loading="loading" :data="list" border stripe>
      <el-table-column prop="name" label="工单名称" min-width="200" show-overflow-tooltip />
      <el-table-column prop="code" label="编码" width="150" show-overflow-tooltip />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)">{{ statusOptions[row.status] || row.status || '-' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="班组" width="110" show-overflow-tooltip>
        <template #default="{ row }">{{ row.workteam_name || '-' }}</template>
      </el-table-column>
      <el-table-column label="执行人" width="90">
        <template #default="{ row }">{{ row.excutor_name || '-' }}</template>
      </el-table-column>
      <el-table-column prop="start_time" label="开始时间" width="165" />
      <el-table-column prop="end_time" label="结束时间" width="165" />
      <el-table-column prop="cost" label="费用" width="80" />
      <el-table-column label="操作" width="230" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openDetail(row)">详情</el-button>
          <el-button v-if="row.status === 'wait_repair'" link type="success" @click="handleStart(row)">开始</el-button>
          <el-button v-if="row.status === 'repairing'" link type="warning" @click="openExecute(row)">执行</el-button>
          <el-button v-if="row.status === 'repairing'" link type="danger" @click="handleEnd(row)">结束</el-button>
          <el-button v-if="row.status === 'wait_accept'" link type="success" @click="openAccept(row)">验收</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination">
      <el-pagination
        background
        layout="total, sizes, prev, pager, next"
        :total="total"
        v-model:current-page="pageNum"
        v-model:page-size="pageSize"
        :page-sizes="[10, 20, 30, 50]"
        @current-change="loadList"
        @size-change="handleSearch"
      />
    </div>

    <!-- 工单详情弹框 -->
    <el-dialog v-model="detailVisible" title="工单详情" width="720px" destroy-on-close>
      <el-descriptions v-if="detail" :column="2" border size="small">
        <el-descriptions-item label="工单名称" :span="2">{{ detail.task.name }}</el-descriptions-item>
        <el-descriptions-item label="编码">{{ detail.task.code }}</el-descriptions-item>
        <el-descriptions-item label="班组">{{ detail.task.workteam_name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="执行人">{{ detail.task.excutor_name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="费用">{{ detail.task.cost }}</el-descriptions-item>
        <el-descriptions-item label="开始时间">{{ detail.task.start_time || '-' }}</el-descriptions-item>
        <el-descriptions-item label="结束时间">{{ detail.task.end_time || '-' }}</el-descriptions-item>
        <el-descriptions-item label="故障原因" :span="2">{{ detail.task.fault_reason || '-' }}</el-descriptions-item>
        <el-descriptions-item label="解决方案" :span="2">{{ detail.task.solution || '-' }}</el-descriptions-item>
        <el-descriptions-item label="实际故障原因" :span="2">{{ detail.task.actual_fault_reason || '-' }}</el-descriptions-item>
        <el-descriptions-item label="实际解决方案" :span="2">{{ detail.task.actual_solution || '-' }}</el-descriptions-item>
        <el-descriptions-item label="工单描述" :span="2">{{ detail.task.description || '-' }}</el-descriptions-item>
        <el-descriptions-item label="报修单" :span="2">
          {{ detail.application_order?.name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="紧急程度">
          {{ detail.application_order?.emergency_degree_name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="故障类别">
          {{ detail.application_order?.fault_category_name || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="维修方式">
          {{ detail.application_order?.repair_method_label || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="计划完成">
          {{ detail.application_order?.plan_done_time || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="报修描述" :span="2">
          {{ detail.application_order?.description || '-' }}
        </el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 执行弹框 -->
    <el-dialog v-model="executeVisible" title="工单执行" width="560px" destroy-on-close>
      <el-form :model="executeForm" label-width="100px">
        <el-form-item label="维修附件">
          <div class="execute-tools">
            <el-button :icon="Upload" @click="featureNotOpen">上传维修图片</el-button>
            <el-button :icon="Box" @click="featureNotOpen">选择使用物料</el-button>
          </div>
        </el-form-item>
        <el-form-item label="实际故障原因">
          <el-input
            v-model="executeForm.actual_fault_reason"
            type="textarea"
            :rows="3"
            placeholder="维修工执行工单时填写实际检查出的故障原因"
          />
        </el-form-item>
        <el-form-item label="实际解决方案">
          <el-input
            v-model="executeForm.actual_solution"
            type="textarea"
            :rows="3"
            placeholder="维修工执行工单时填写实际采用的解决方案"
          />
        </el-form-item>
        <el-form-item label="费用">
          <el-input-number v-model="executeForm.cost" :min="0" :precision="2" style="width: 180px" />
        </el-form-item>
        <el-form-item label="工单描述">
          <el-input v-model="executeForm.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="executeVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitExecute">保存</el-button>
      </template>
    </el-dialog>

    <!-- 验收弹框 -->
    <el-dialog v-model="acceptVisible" title="工单验收" width="560px" destroy-on-close>
      <el-form ref="acceptFormRef" :model="acceptForm" :rules="acceptRules" label-width="100px">
        <el-form-item label="实际故障原因">
          <el-input v-model="acceptForm.actual_fault_reason" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="实际解决方案">
          <el-input v-model="acceptForm.actual_solution" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="验收图片">
          <div class="execute-tools">
            <el-button :icon="Picture" @click="featureNotOpen">上传图片</el-button>
          </div>
        </el-form-item>
        <el-form-item label="验收结果" prop="is_pass">
          <el-radio-group v-model="acceptForm.is_pass">
            <el-radio :value="true">通过</el-radio>
            <el-radio :value="false">不通过</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="实际费用">
          <el-input-number v-model="acceptForm.actual_cost" :min="0" :precision="2" style="width: 180px" />
        </el-form-item>
        <el-form-item label="验收说明">
          <el-input v-model="acceptForm.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="acceptVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitAccept">提交验收</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Upload, Box, Picture } from '@element-plus/icons-vue'
import request from '../api'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = ref(30)

const query = reactive({ name: '', code: '', status: null, workteam_id: null })
const workteamOptions = ref([])

// 工单状态（取自报修单状态）
const statusOptions = {
  no_distribution: '未派单',
  wait_repair: '待维修',
  repairing: '维修中',
  wait_accept: '待验收',
  accept_not_pass: '验收未通过',
  done: '完成',
}
function statusTagType(status) {
  const map = {
    no_distribution: 'info',
    wait_repair: 'warning',
    repairing: 'primary',
    wait_accept: 'warning',
    accept_not_pass: 'danger',
    done: 'success',
  }
  return map[status] || 'info'
}

// 详情
const detailVisible = ref(false)
const detail = ref(null)

// 执行
const executeVisible = ref(false)
const executingRow = ref(null)
const executeForm = reactive({ actual_fault_reason: '', actual_solution: '', cost: 0, description: '' })

// 验收
const acceptVisible = ref(false)
const acceptingRow = ref(null)
const acceptFormRef = ref()
const acceptForm = reactive({ actual_fault_reason: '', actual_solution: '', is_pass: true, actual_cost: 0, description: '' })
const acceptRules = { is_pass: [{ required: true, message: '请选择验收结果', trigger: 'change' }] }

const submitting = ref(false)

// 查询列表
async function loadList() {
  loading.value = true
  try {
    const res = await request.post('/maintenance/repairtask/list', {
      pageNum: pageNum.value,
      pageSize: pageSize.value,
      name: query.name || undefined,
      code: query.code || undefined,
      status: query.status || undefined,
      workteam_id: query.workteam_id || undefined,
    })
    list.value = res.data.list || []
    total.value = res.data.total || 0
  } catch {
    // 错误提示已由拦截器统一处理
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  pageNum.value = 1
  loadList()
}

function handleReset() {
  query.name = ''
  query.code = ''
  query.status = null
  query.workteam_id = null
  handleSearch()
}

async function loadWorkteamOptions() {
  try {
    const res = await request.post('/organization/workteam/selects', {})
    workteamOptions.value = res.data || []
  } catch {
    // 错误提示已由拦截器统一处理
  }
}

// 详情
async function openDetail(row) {
  try {
    const res = await request.post('/maintenance/repairtask/detail_info', { id: row.id })
    detail.value = res.data
    detailVisible.value = true
  } catch {
    // 错误提示已由拦截器统一处理
  }
}

// 开始
async function handleStart(row) {
  try {
    await ElMessageBox.confirm('确定开始该维修工单吗？开始后工单状态将变为维修中。', '提示', { type: 'info' })
  } catch {
    return
  }
  try {
    await request.post('/maintenance/repairtask/start', { id: row.id })
    ElMessage.success('工单已开始')
    loadList()
  } catch {
    // 错误提示已由拦截器统一处理
  }
}

// 未开放功能提示（本项目仅作 AI 诊断相关逻辑演示）
function featureNotOpen() {
  ElMessage.info('此项目仅作AI诊断相关逻辑演示，其他功能未开放')
}

// 执行：实际故障原因/解决方案默认填充派发工单时的故障原因和解决方案（已有实际值则优先回填实际值）
function openExecute(row) {
  executingRow.value = row
  executeForm.actual_fault_reason = row.actual_fault_reason || row.fault_reason || ''
  executeForm.actual_solution = row.actual_solution || row.solution || ''
  executeForm.cost = row.cost || 0
  executeForm.description = row.description || ''
  executeVisible.value = true
}

async function submitExecute() {
  submitting.value = true
  try {
    await request.post('/maintenance/repairtask/execute', {
      id: executingRow.value.id,
      actual_fault_reason: executeForm.actual_fault_reason,
      actual_solution: executeForm.actual_solution,
      cost: executeForm.cost,
      description: executeForm.description,
    })
    ElMessage.success('工单执行数据已保存')
    executeVisible.value = false
    loadList()
  } catch {
    // 错误提示已由拦截器统一处理
  } finally {
    submitting.value = false
  }
}

// 结束
async function handleEnd(row) {
  try {
    await ElMessageBox.confirm('确定结束该维修工单吗？结束后报修单将进入待验收状态。', '提示', { type: 'warning' })
  } catch {
    return
  }
  try {
    await request.post('/maintenance/repairtask/end', { id: row.id })
    ElMessage.success('工单已结束')
    loadList()
  } catch {
    // 错误提示已由拦截器统一处理
  }
}

// 验收：实际故障原因/解决方案直接从维修工单的实际值填充（可修改）
function openAccept(row) {
  acceptingRow.value = row
  acceptForm.actual_fault_reason = row.actual_fault_reason || ''
  acceptForm.actual_solution = row.actual_solution || ''
  acceptForm.is_pass = true
  acceptForm.actual_cost = row.cost || 0
  acceptForm.description = ''
  acceptVisible.value = true
}

async function submitAccept() {
  try {
    await acceptFormRef.value.validate()
  } catch {
    return
  }
  submitting.value = true
  try {
    await request.post('/maintenance/repairtask/accept', {
      id: acceptingRow.value.id,
      is_pass: acceptForm.is_pass,
      actual_fault_reason: acceptForm.actual_fault_reason,
      actual_solution: acceptForm.actual_solution,
      actual_cost: acceptForm.actual_cost,
      description: acceptForm.description,
    })
    ElMessage.success('验收完成')
    acceptVisible.value = false
    loadList()
  } catch {
    // 错误提示已由拦截器统一处理
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadList()
  loadWorkteamOptions()
})
</script>

<style scoped>
.repair-order {
  background: #fff;
  border-radius: 6px;
  padding: 16px;
  min-height: 100%;
  box-sizing: border-box;
}
.search-bar {
  margin-bottom: 4px;
}
.pagination {
  margin-top: 14px;
  display: flex;
  justify-content: flex-end;
}
.execute-tools {
  display: flex;
  gap: 10px;
}
</style>
