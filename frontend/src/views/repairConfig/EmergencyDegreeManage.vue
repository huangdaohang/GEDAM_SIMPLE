<template>
  <div class="emergency-degree-manage">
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
      <el-form-item>
        <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
        <el-button :icon="Refresh" @click="handleReset">重置</el-button>
      </el-form-item>
      <el-form-item class="add-btn">
        <el-button type="primary" :icon="Plus" @click="openAdd">新增紧急程度</el-button>
      </el-form-item>
    </el-form>

    <!-- 列表 -->
    <el-table v-loading="loading" :data="list" border stripe>
      <el-table-column prop="name" label="名称" min-width="140" show-overflow-tooltip />
      <el-table-column prop="code" label="编码" width="150" show-overflow-tooltip />
      <el-table-column prop="order" label="排序" width="80" />
      <el-table-column prop="description" label="描述" min-width="160" show-overflow-tooltip />
      <el-table-column prop="created_at" label="创建时间" width="165" />
      <el-table-column label="操作" width="130" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-popconfirm title="确定删除该紧急程度吗？" width="190" @confirm="handleDelete(row)">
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
      :title="isEdit ? '编辑紧急程度' : '新增紧急程度'"
      width="520px"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="如：一般 / 紧急 / 特急" />
        </el-form-item>
        <el-form-item label="编码" prop="code">
          <el-input v-model="form.code" placeholder="如：normal / urgent / critical" />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="form.order" :min="0" :max="9999" style="width: 160px" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="2" />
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

const query = reactive({ name: '' })

// 表单
const dialogVisible = ref(false)
const isEdit = ref(false)
const saving = ref(false)
const formRef = ref()
const emptyForm = () => ({
  id: null,
  name: '',
  code: '',
  order: 0,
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
    const res = await request.post('/maintenance/emergencydegree/list', {
      pageNum: pageNum.value,
      pageSize: pageSize.value,
      name: query.name || undefined,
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
  handleSearch()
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
    order: row.order,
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
      order: form.order,
      description: form.description,
    }
    if (isEdit.value) {
      await request.post('/maintenance/emergencydegree/edit', { id: form.id, ...payload })
      ElMessage.success('紧急程度修改成功')
    } else {
      await request.post('/maintenance/emergencydegree/add', payload)
      ElMessage.success('紧急程度添加成功')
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
    await request.post('/maintenance/emergencydegree/delete', { id: row.id })
    ElMessage.success('紧急程度已删除')
    if (list.value.length === 1 && pageNum.value > 1) pageNum.value -= 1
    loadList()
  } catch {
    // 错误提示已由拦截器统一处理
  }
}

onMounted(loadList)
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
</style>
