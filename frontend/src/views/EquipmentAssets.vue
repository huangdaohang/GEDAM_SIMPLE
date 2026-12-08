<template>
  <div class="equipment-assets">
    <!-- 搜索栏 -->
    <el-form :inline="true" class="search-bar">
      <el-form-item label="名称">
        <el-input
          v-model="query.name"
          placeholder="设备名称"
          clearable
          style="width: 160px"
          @keyup.enter="handleSearch"
        />
      </el-form-item>
      <el-form-item label="编码/型号">
        <el-input
          v-model="query.code"
          placeholder="编码或规格型号"
          clearable
          style="width: 170px"
          @keyup.enter="handleSearch"
        />
      </el-form-item>
      <el-form-item label="状态">
        <el-select v-model="query.assetstatus_id" placeholder="全部" clearable style="width: 140px">
          <el-option v-for="s in statusOptions" :key="s.id" :label="s.name" :value="s.id" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
        <el-button :icon="Refresh" @click="handleReset">重置</el-button>
      </el-form-item>
      <el-form-item class="add-btn">
        <el-button type="primary" :icon="Plus" @click="openAdd">新增设备</el-button>
      </el-form-item>
    </el-form>

    <!-- 设备列表 -->
    <el-table v-loading="loading" :data="list" border stripe>
      <el-table-column prop="name" label="名称" min-width="130" show-overflow-tooltip />
      <el-table-column prop="code" label="编码" width="130" show-overflow-tooltip />
      <el-table-column prop="model" label="规格型号" width="110" show-overflow-tooltip />
      <el-table-column prop="unit" label="单位" width="70" />
      <el-table-column label="资产状态" width="95">
        <template #default="{ row }">{{ row.assetstatus_name || '-' }}</template>
      </el-table-column>
      <el-table-column label="资产类别" width="110" show-overflow-tooltip>
        <template #default="{ row }">{{ row.assetcategory_name || '-' }}</template>
      </el-table-column>
      <el-table-column label="厂商" width="100" show-overflow-tooltip>
        <template #default="{ row }">{{ row.assetvendor_name || '-' }}</template>
      </el-table-column>
      <el-table-column label="品牌" width="100" show-overflow-tooltip>
        <template #default="{ row }">{{ row.assetbrand_name || '-' }}</template>
      </el-table-column>
      <el-table-column label="入库状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.process_status === 'done' ? 'success' : 'info'">
            {{ row.process_status === 'done' ? '已生效' : '草稿' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="165" />
      <el-table-column label="操作" width="130" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-popconfirm title="确定删除该设备吗？" width="180" @confirm="handleDelete(row)">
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
      :title="isEdit ? '编辑设备' : '新增设备'"
      width="660px"
      destroy-on-close
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="名称" prop="name">
              <el-input v-model="form.name" placeholder="设备名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="编码" prop="code">
              <el-input v-model="form.code" placeholder="设备编码（唯一）" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="序列号">
              <el-input v-model="form.sequence_number" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="规格型号">
              <el-input v-model="form.model" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计量单位">
              <el-input v-model="form.unit" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="RFID">
              <el-input v-model="form.rfid" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="资产状态">
              <el-select v-model="form.assetstatus_id" placeholder="请选择" clearable style="width: 100%">
                <el-option v-for="s in statusOptions" :key="s.id" :label="s.name" :value="s.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="资产类别">
              <el-select v-model="form.assetcategory_id" placeholder="请选择" clearable filterable style="width: 100%">
                <el-option v-for="c in categoryOptions" :key="c.id" :label="c.name" :value="c.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="厂商">
              <el-select v-model="form.assetvendor_id" placeholder="请选择" clearable filterable style="width: 100%">
                <el-option v-for="v in vendorOptions" :key="v.id" :label="v.name" :value="v.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="品牌">
              <el-select v-model="form.assetbrand_id" placeholder="请选择" clearable filterable style="width: 100%">
                <el-option v-for="b in brandOptions" :key="b.id" :label="b.name" :value="b.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="资产来源">
              <el-select v-model="form.asset_from_id" placeholder="请选择" clearable style="width: 100%">
                <el-option v-for="i in fromOptions" :key="i.id" :label="i.label" :value="i.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="价值级别">
              <el-select v-model="form.asset_value_level" style="width: 100%">
                <el-option v-for="(label, val) in valueLevelOptions" :key="val" :label="label" :value="val" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="用途">
              <el-input v-model="form.utilization" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="详细位置">
              <el-input v-model="form.detail_address" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="入库状态">
              <el-radio-group v-model="form.process_status">
                <el-radio value="done">生效</el-radio>
                <el-radio value="draft">草稿</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="描述">
              <el-input v-model="form.description" type="textarea" :rows="2" />
            </el-form-item>
          </el-col>
        </el-row>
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
import request from '../api'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = ref(30)

const query = reactive({ name: '', code: '', assetstatus_id: null })

// 下拉选项
const statusOptions = ref([])
const categoryOptions = ref([])
const vendorOptions = ref([])
const brandOptions = ref([])
const fromOptions = ref([])
const valueLevelOptions = {
  consumable: '易耗品',
  high: '高价值',
  low: '低价值',
  norm: '标准物品',
}

// 表单
const dialogVisible = ref(false)
const isEdit = ref(false)
const saving = ref(false)
const formRef = ref()
const emptyForm = () => ({
  id: null,
  name: '',
  code: '',
  sequence_number: '',
  rfid: '',
  model: '',
  unit: '',
  utilization: '',
  detail_address: '',
  description: '',
  assetstatus_id: null,
  assetcategory_id: null,
  assetvendor_id: null,
  assetbrand_id: null,
  asset_from_id: null,
  asset_value_level: 'norm',
  process_status: 'done',
})
const form = reactive(emptyForm())
const rules = {
  name: [{ required: true, message: '请输入设备名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入设备编码', trigger: 'blur' }],
}

// 查询列表（后端为 POST + JSON body）
async function loadList() {
  loading.value = true
  try {
    const res = await request.post('/machineManage/machine/list', {
      pageNum: pageNum.value,
      pageSize: pageSize.value,
      name: query.name || undefined,
      code: query.code || undefined,
      assetstatus_id: query.assetstatus_id || undefined,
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
  query.assetstatus_id = null
  handleSearch()
}

// 加载下拉选项（真实调用后端基础数据接口）
async function loadOptions() {
  try {
    const [catRes, venRes, braRes, staRes, fromRes] = await Promise.all([
      request.post('/baseinfo/assetcategory/selects', {}),
      request.post('/baseinfo/assetvendor/selects', {}),
      request.post('/baseinfo/assetbrand/selects', {}),
      request.post('/baseinfo/assetstatus/selects', {}),
      request.post('/baseinfo/valuedict/get_items', { code: 'asset_from' }),
    ])
    categoryOptions.value = (catRes.data || []).map((d) => ({ id: d.id, name: d.name }))
    vendorOptions.value = (venRes.data || []).map((d) => ({ id: d.id, name: d.name }))
    brandOptions.value = (braRes.data || []).map((d) => ({ id: d.id, name: d.name }))
    statusOptions.value = (staRes.data || []).map((d) => ({ id: d.id, name: d.name }))
    fromOptions.value = fromRes.data || []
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

// 编辑：用列表行数据回填表单
function openEdit(row) {
  isEdit.value = true
  Object.assign(form, emptyForm(), {
    id: row.id,
    name: row.name,
    code: row.code,
    sequence_number: row.sequence_number,
    rfid: row.rfid,
    model: row.model,
    unit: row.unit,
    utilization: row.utilization,
    detail_address: row.detail_address,
    description: row.description,
    assetstatus_id: row.assetstatus_id,
    assetcategory_id: row.assetcategory_id,
    assetvendor_id: row.assetvendor_id,
    assetbrand_id: row.assetbrand_id,
    asset_from_id: row.asset_from_id,
    asset_value_level: row.asset_value_level || 'norm',
    process_status: row.process_status || 'done',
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
    const payload = { ...form }
    if (isEdit.value) {
      await request.post('/machineManage/machine/edit', payload)
      ElMessage.success('设备修改成功')
    } else {
      await request.post('/machineManage/machine/register', payload)
      ElMessage.success('设备登记成功')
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
    await request.post('/machineManage/machine/delete', { id: row.id })
    ElMessage.success('设备已删除')
    // 当前页删空时回退一页
    if (list.value.length === 1 && pageNum.value > 1) pageNum.value -= 1
    loadList()
  } catch {
    // 错误提示已由拦截器统一处理
  }
}

onMounted(() => {
  loadList()
  loadOptions()
})
</script>

<style scoped>
.equipment-assets {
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
</style>
