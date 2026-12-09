<template>
  <div class="fault-reason-manage">
    <!-- 搜索栏 -->
    <el-form :inline="true" class="search-bar">
      <el-form-item label="名称/编码">
        <el-input
          v-model="query.name"
          placeholder="按名称或编码搜索"
          clearable
          style="width: 200px"
          @keyup.enter="handleSearch"
        />
      </el-form-item>
      <el-form-item label="故障类别">
        <el-select v-model="query.fault_category_id" placeholder="全部" clearable filterable style="width: 180px">
          <el-option
            v-for="c in categoryOptions"
            :key="c.id"
            :label="c.full_name || c.name"
            :value="c.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="query.enabled" placeholder="全部" clearable style="width: 110px">
          <el-option label="启用" :value="true" />
          <el-option label="禁用" :value="false" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
        <el-button :icon="Refresh" @click="handleReset">重置</el-button>
      </el-form-item>
      <el-form-item class="add-btn">
        <el-button type="primary" :icon="Plus" @click="openAdd">新增故障原因</el-button>
      </el-form-item>
    </el-form>

    <!-- 列表 -->
    <el-table v-loading="loading" :data="list" border stripe>
      <el-table-column prop="name" label="名称" min-width="140" show-overflow-tooltip />
      <el-table-column prop="code" label="编码" width="130" show-overflow-tooltip />
      <el-table-column label="故障类别" width="110" show-overflow-tooltip>
        <template #default="{ row }">{{ row.fault_category_name || '-' }}</template>
      </el-table-column>
      <el-table-column label="标准耗时" width="95">
        <template #default="{ row }">{{ row.standard_time_limit }} 分钟</template>
      </el-table-column>
      <el-table-column label="启用" width="75">
        <template #default="{ row }">
          <el-tag :type="row.enabled ? 'success' : 'info'">{{ row.enabled ? '启用' : '禁用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="description" label="描述" min-width="130" show-overflow-tooltip />
      <el-table-column prop="created_at" label="创建时间" width="165" />
      <el-table-column label="操作" width="130" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-popconfirm title="确定删除该故障原因吗？" width="190" @confirm="handleDelete(row)">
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
      :title="isEdit ? '编辑故障原因' : '新增故障原因'"
      width="560px"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="名称" prop="name">
              <el-input v-model="form.name" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="编码" prop="code">
              <el-input v-model="form.code" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="标准耗时">
              <el-input-number v-model="form.standard_time_limit" :min="0" :max="100000" style="width: 100%" />
              <span class="unit">分钟</span>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="故障类别">
              <el-select v-model="form.fault_category_id" placeholder="请选择" clearable filterable style="width: 100%">
                <el-option
                  v-for="c in categoryOptions"
                  :key="c.id"
                  :label="c.full_name || c.name"
                  :value="c.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="启用">
              <el-switch v-model="form.enabled" active-text="启用" inactive-text="禁用" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="内容">
          <el-input v-model="form.content" placeholder="故障现象内容描述" />
        </el-form-item>
        <el-form-item label="解决方案">
          <el-input v-model="form.solution" type="textarea" :rows="3" placeholder="处理方案" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" />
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
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Refresh, Plus } from '@element-plus/icons-vue'
import request from '../../api'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = ref(30)

const query = reactive({ name: '', fault_category_id: null, enabled: null })

// 故障类别下拉
const categoryOptions = ref([])

// 表单
const dialogVisible = ref(false)
const isEdit = ref(false)
const saving = ref(false)
const formRef = ref()
const emptyForm = () => ({
  id: null,
  name: '',
  code: '',
  standard_time_limit: 120,
  fault_category_id: null,
  content: '',
  solution: '',
  enabled: true,
  description: '',
})
const form = reactive(emptyForm())
const rules = {
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入编码', trigger: 'blur' }],
}

// 查询列表
async function loadList() {
  loading.value = true
  try {
    const res = await request.post('/maintenance/faultreason/list', {
      pageNum: pageNum.value,
      pageSize: pageSize.value,
      name: query.name || undefined,
      fault_category_id: query.fault_category_id || undefined,
      enabled: query.enabled === null ? undefined : query.enabled,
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
  query.fault_category_id = null
  query.enabled = null
  handleSearch()
}

async function loadCategoryOptions() {
  try {
    const res = await request.post('/maintenance/faultcategory/flat_selects', {})
    categoryOptions.value = res.data || []
  } catch {
    // 错误提示已由拦截器统一处理
  }
}

// 新增
function openAdd() {
  isEdit.value = false
  Object.assign(form, emptyForm())
  dialogVisible.value = true
}

// 编辑：用行数据回填
function openEdit(row) {
  isEdit.value = true
  Object.assign(form, emptyForm(), {
    id: row.id,
    name: row.name,
    code: row.code,
    standard_time_limit: row.standard_time_limit ?? 120,
    fault_category_id: row.fault_category_id,
    content: row.content,
    solution: row.solution,
    enabled: row.enabled,
    description: row.description,
  })
  dialogVisible.value = true
}

// 保存（新增/编辑走不同后端接口）
async function handleSave() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  saving.value = true
  try {
    const payload = {
      name: form.name,
      code: form.code,
      standard_time_limit: form.standard_time_limit,
      fault_category_id: form.fault_category_id,
      content: form.content,
      solution: form.solution,
      enabled: form.enabled,
      description: form.description,
    }
    if (isEdit.value) {
      await request.post('/maintenance/faultreason/edit', { id: form.id, ...payload })
      ElMessage.success('故障原因修改成功')
    } else {
      await request.post('/maintenance/faultreason/add', payload)
      ElMessage.success('故障原因添加成功')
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
    await request.post('/maintenance/faultreason/delete', { id: row.id })
    ElMessage.success('故障原因已删除')
    if (list.value.length === 1 && pageNum.value > 1) pageNum.value -= 1
    loadList()
  } catch {
    // 错误提示已由拦截器统一处理
  }
}

onMounted(() => {
  loadList()
  loadCategoryOptions()
})
</script>

<style scoped>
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
.unit {
  margin-left: 6px;
  color: #909399;
}
</style>
