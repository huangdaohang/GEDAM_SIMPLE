<template>
  <div class="repair-config">
    <!-- 顶部工具条 -->
    <div class="toolbar">
      <el-popconfirm
        title="将按内置数据初始化冲压设备故障类别和故障原因，确定继续？"
        width="320"
        @confirm="handleInit"
      >
        <template #reference>
          <el-button type="primary" :icon="MagicStick" :loading="initializing">
            初始化冲压故障配置
          </el-button>
        </template>
      </el-popconfirm>
    </div>

    <el-tabs v-model="activeTab">
      <!-- lazy：每次切换到该页签时重新挂载，保证数据最新；refreshKey 变化强制重新加载 -->
      <el-tab-pane label="故障类别" name="category" lazy>
        <FaultCategoryManage :key="refreshKey" />
      </el-tab-pane>
      <el-tab-pane label="故障原因" name="reason" lazy>
        <FaultReasonManage :key="refreshKey" />
      </el-tab-pane>
      <el-tab-pane label="紧急程度" name="emergency" lazy>
        <EmergencyDegreeManage :key="refreshKey" />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { MagicStick } from '@element-plus/icons-vue'
import request from '../../api'
import FaultCategoryManage from './FaultCategoryManage.vue'
import FaultReasonManage from './FaultReasonManage.vue'
import EmergencyDegreeManage from './EmergencyDegreeManage.vue'

const activeTab = ref('category')
const initializing = ref(false)
const refreshKey = ref(0)

// 调用后端接口，按内置 JSON 初始化冲压设备故障配置
async function handleInit() {
  initializing.value = true
  try {
    const res = await request.post('/maintenance/faultconfig/init', {})
    ElMessage.success(res.msg || '初始化成功')
    // 强制当前页签重新挂载，刷新数据
    refreshKey.value += 1
  } catch {
    // 错误提示已由拦截器统一处理
  } finally {
    initializing.value = false
  }
}
</script>

<style scoped>
.repair-config {
  background: #fff;
  border-radius: 6px;
  padding: 16px;
  min-height: 100%;
  box-sizing: border-box;
}
.toolbar {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 4px;
}
</style>
