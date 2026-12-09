<template>
  <div class="fault-application">
    <!-- 搜索栏 -->
    <el-form :inline="true" class="search-bar">
      <el-form-item label="名称">
        <el-input
          v-model="query.name"
          placeholder="故障申请名称"
          clearable
          style="width: 170px"
          @keyup.enter="handleSearch"
        />
      </el-form-item>
      <el-form-item label="编码">
        <el-input
          v-model="query.code"
          placeholder="申请单编码"
          clearable
          style="width: 160px"
          @keyup.enter="handleSearch"
        />
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="query.status" placeholder="全部" clearable style="width: 130px">
          <el-option v-for="(label, val) in statusOptions" :key="val" :label="label" :value="val" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
        <el-button :icon="Refresh" @click="handleReset">重置</el-button>
      </el-form-item>
      <el-form-item class="add-btn">
        <el-button type="primary" :icon="Plus" @click="openAdd">新增故障申请</el-button>
      </el-form-item>
    </el-form>

    <!-- 申请列表 -->
    <el-table v-loading="loading" :data="list" border stripe>
      <el-table-column prop="name" label="名称" min-width="150" show-overflow-tooltip />
      <el-table-column prop="code" label="编码" width="150" show-overflow-tooltip />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)">{{ statusOptions[row.status] || row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="紧急程度" width="90">
        <template #default="{ row }">{{ row.emergency_degree_name || '-' }}</template>
      </el-table-column>
      <el-table-column label="故障类别" width="100" show-overflow-tooltip>
        <template #default="{ row }">{{ row.fault_category_name || '-' }}</template>
      </el-table-column>
      <el-table-column label="故障原因" width="110" show-overflow-tooltip>
        <template #default="{ row }">{{ row.fault_reason_name || '-' }}</template>
      </el-table-column>
      <el-table-column label="维修方式" width="100">
        <template #default="{ row }">{{ row.repair_method_label || '-' }}</template>
      </el-table-column>
      <el-table-column label="AI诊断" min-width="210" show-overflow-tooltip>
        <template #default="{ row }">
          <template v-if="row.ai_fault_reason">
            <el-tag v-if="row.ai_fault_category" size="small" type="primary" class="ai-cat-tag">
              {{ row.ai_fault_category }}
            </el-tag>
            <el-tooltip
              v-if="row.ai_solution"
              :content="`解决方案：${row.ai_solution}`"
              placement="top"
              :show-after="300"
            >
              <span class="ai-reason">{{ row.ai_fault_reason }}</span>
            </el-tooltip>
            <span v-else class="ai-reason">{{ row.ai_fault_reason }}</span>
          </template>
          <span v-else class="ai-empty">—</span>
        </template>
      </el-table-column>
      <el-table-column label="知识状态" width="110">
        <template #default="{ row }">
          <template v-if="row.ai_knowledge_status">
            <el-tag
              size="small"
              :type="knowledgeTagType(row.ai_knowledge_status)"
            >
              {{ knowledgeStatusLabels[row.ai_knowledge_status] || row.ai_knowledge_status }}
            </el-tag>
            <el-tag v-if="row.ai_is_adopted" size="small" type="success" class="ai-adopted-tag">
              已采纳
            </el-tag>
          </template>
          <span v-else class="ai-empty">—</span>
        </template>
      </el-table-column>
      <el-table-column label="申请组织" width="110" show-overflow-tooltip>
        <template #default="{ row }">{{ row.application_organ_name || '-' }}</template>
      </el-table-column>
      <el-table-column prop="applicationDate" label="申请日期" width="110" />
      <el-table-column prop="plan_done_time" label="计划完成" width="160" />
      <el-table-column prop="created_at" label="创建时间" width="165" />
      <el-table-column label="操作" width="210" fixed="right">
        <template #default="{ row }">
          <el-button
            v-if="canDispatch && row.status === 'no_distribution'"
            link
            type="warning"
            @click="handleDispatch(row)"
          >
            派单
          </el-button>
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-popconfirm title="确定删除该故障申请吗？" width="190" @confirm="handleDelete(row)">
            <template #reference>
              <el-button link type="danger">删除</el-button>
            </template>
          </el-popconfirm>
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

    <!-- 新增/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑故障申请' : '新增故障申请'"
      width="620px"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="如：1号车床主轴异响报修" />
        </el-form-item>
        <el-form-item label="编码" prop="code">
          <el-input v-model="form.code" :placeholder="isEdit ? '申请单编码' : '留空自动生成'" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="紧急程度">
              <el-select v-model="form.emergency_degree_id" placeholder="请选择" clearable style="width: 100%">
                <el-option v-for="e in emergencyOptions" :key="e.id" :label="e.name" :value="e.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="故障类别">
              <el-select v-model="form.fault_category_id" placeholder="请选择" clearable filterable style="width: 100%">
                <el-option v-for="c in categoryOptions" :key="c.id" :label="c.name" :value="c.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="故障原因">
              <el-select
                v-model="form.fault_reason_id"
                placeholder="请选择"
                clearable
                filterable
                style="width: 100%"
                :disabled="!form.fault_category_id && reasonOptions.length === 0"
              >
                <el-option v-for="r in reasonOptions" :key="r.id" :label="r.name" :value="r.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="维修方式">
              <el-select v-model="form.repair_method_id" placeholder="请选择" clearable style="width: 100%">
                <el-option v-for="m in methodOptions" :key="m.id" :label="m.label" :value="m.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <!-- 计划完成时间不在此填写：派单时由派单人员填写 -->
        </el-row>
        <el-form-item v-if="!isEdit" label="报修设备">
          <el-select
            v-model="form.machine_ids"
            multiple
            filterable
            placeholder="选择报修设备（可多选）"
            style="width: 100%"
          >
            <el-option
              v-for="m in machineOptions"
              :key="m.id"
              :label="`${m.name}（${m.code}）`"
              :value="m.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="故障现象描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Refresh, Plus } from '@element-plus/icons-vue'
import request from '../api'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = ref(30)

const query = reactive({ name: '', code: '', status: null })

// 报修单状态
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

// AI 诊断知识状态
const knowledgeStatusLabels = {
  raw: '原始',
  verified: '已验证',
  promoted: '已晋升',
}
function knowledgeTagType(status) {
  const map = { raw: 'info', verified: 'warning', promoted: 'success' }
  return map[status] || 'info'
}

// 下拉选项
const emergencyOptions = ref([])
const categoryOptions = ref([])
const reasonOptions = ref([])
const methodOptions = ref([])
const machineOptions = ref([])

// 当前用户权限（来自 /api/rbac/menu/list，menu_type=2 为权限项）
const permCodes = ref(new Set())
const canDispatch = computed(() => permCodes.value.has('dispatch'))

// 表单
const dialogVisible = ref(false)
const isEdit = ref(false)
const saving = ref(false)
const formRef = ref()
const emptyForm = () => ({
  id: null,
  name: '',
  code: '',
  emergency_degree_id: null,
  fault_category_id: null,
  fault_reason_id: null,
  repair_method_id: null,
  description: '',
  machine_ids: [],
})
const form = reactive(emptyForm())
const rules = {
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
}

// 查询列表（后端为 POST + JSON body）
async function loadList() {
  loading.value = true
  try {
    const res = await request.post('/maintenance/repairapplicationorder/list', {
      pageNum: pageNum.value,
      pageSize: pageSize.value,
      name: query.name || undefined,
      code: query.code || undefined,
      status: query.status || undefined,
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
  handleSearch()
}

// 加载下拉选项（真实调用后端接口）
async function loadOptions() {
  try {
    const [emeRes, catRes, metRes, macRes] = await Promise.all([
      request.post('/maintenance/emergencydegree/selects', {}),
      request.post('/maintenance/faultcategory/flat_selects', {}),
      request.post('/baseinfo/valuedict/get_items', { code: 'repair_method' }),
      request.post('/machineManage/machine/selects', {}),
    ])
    emergencyOptions.value = (emeRes.data || []).map((d) => ({ id: d.id, name: d.name }))
    // flat_selects 返回全部类别（含子类别），用 full_name 展示层级关系
    categoryOptions.value = (catRes.data || []).map((d) => ({ id: d.id, name: d.full_name || d.name }))
    methodOptions.value = metRes.data || []
    machineOptions.value = macRes.data || []
    // 故障原因默认加载全部（未选类别时）
    loadReasonOptions()
  } catch {
    // 错误提示已由拦截器统一处理
  }
}

// 加载故障原因下拉（后端 fault_reason_selects；传类别时按类别过滤）
async function loadReasonOptions(faultCategoryId) {
  try {
    const res = await request.post('/maintenance/faultreason/selects', {
      fault_category_id: faultCategoryId || undefined,
    })
    reasonOptions.value = res.data || []
  } catch {
    // 错误提示已由拦截器统一处理
  }
}

// 加载当前用户权限（真实调用后端 rbac 菜单权限接口）
async function loadPermissions() {
  try {
    const res = await request.post('/rbac/menu/list', {})
    const codes = new Set()
    for (const item of res.data || []) {
      if (item.menu_type === 2 && item.code) {
        codes.add(item.code)
      }
    }
    permCodes.value = codes
  } catch {
    // 权限获取失败时按钮默认不显示
  }
}

// 派单（按钮已按权限展示，派单功能暂未接入后端）
function handleDispatch(row) {
  ElMessage.info(`「${row.name}」派单功能暂未接入，敬请期待`)
}

// 新增：打开表单时从后端获取默认名称（日期+流水号+故障申请）
async function openAdd() {
  isEdit.value = false
  Object.assign(form, emptyForm())
  dialogVisible.value = true
  try {
    const res = await request.post('/maintenance/repairapplicationorder/next_name', {})
    if (res.data?.name) {
      form.name = res.data.name
    }
  } catch {
    // 获取默认名称失败不阻塞表单使用
  }
}

// 编辑：用列表行数据回填表单（报修设备明细不支持编辑，保持不变）
function openEdit(row) {
  isEdit.value = true
  Object.assign(form, emptyForm(), {
    id: row.id,
    name: row.name,
    code: row.code,
    emergency_degree_id: row.emergency_degree_id,
    fault_category_id: row.fault_category_id,
    fault_reason_id: row.fault_reason_id,
    repair_method_id: row.repair_method_id,
    description: row.description,
  })
  dialogVisible.value = true
  // 按行数据的类别加载故障原因选项（未选类别则加载全部）
  loadReasonOptions(row.fault_category_id)
}

// 类别变化时重新加载该类别下的故障原因，并清空不属于该类别的已选原因
watch(
  () => form.fault_category_id,
  (newCategoryId) => {
    if (!newCategoryId) {
      loadReasonOptions()
    } else {
      loadReasonOptions(newCategoryId)
      const stillValid = reasonOptions.value.some((r) => r.id === form.fault_reason_id)
      if (form.fault_reason_id && !stillValid) {
        form.fault_reason_id = null
      }
    }
  }
)

// 保存（新增/编辑走不同后端接口）
async function handleSave() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  saving.value = true
  try {
    const payload = { ...form }
    if (isEdit.value) {
      delete payload.machine_ids
      await request.post('/maintenance/repairapplicationorder/edit', payload)
      ElMessage.success('故障申请修改成功')
    } else {
      await request.post('/maintenance/repairapplicationorder/add', payload)
      ElMessage.success('故障申请登记成功')
    }
    dialogVisible.value = false
    loadList()
  } catch {
    // 错误提示已由拦截器统一处理
  } finally {
    saving.value = false
  }
}

// 删除
async function handleDelete(row) {
  try {
    await request.post('/maintenance/repairapplicationorder/delete', { id: row.id })
    ElMessage.success('故障申请已删除')
    if (list.value.length === 1 && pageNum.value > 1) pageNum.value -= 1
    loadList()
  } catch {
    // 错误提示已由拦截器统一处理
  }
}

onMounted(() => {
  loadList()
  loadOptions()
  loadPermissions()
})
</script>

<style scoped>
.fault-application {
  background: #fff;
  border-radius: 6px;
  padding: 16px;
  min-height: 100%;
  box-sizing: border-box;
}
.search-bar {
  margin-bottom: 4px;
}
.search-bar .add-btn {
  float: right;
  margin-right: 0;
}
.pagination {
  margin-top: 14px;
  display: flex;
  justify-content: flex-end;
}
.ai-cat-tag {
  margin-right: 6px;
}
.ai-reason {
  color: #606266;
  font-size: 13px;
}
.ai-adopted-tag {
  margin-left: 6px;
}
.ai-empty {
  color: #c0c4cc;
}
</style>
