<template>
  <el-container class="layout">
    <!-- 左侧导航 -->
    <el-aside width="230px" class="sidebar">
      <div class="logo">GEDAM 资产管理系统</div>
      <el-scrollbar>
        <el-menu
          :default-active="activeMenuId"
          background-color="#304156"
          text-color="#bfcbd9"
          active-text-color="#409eff"
          :collapse-transition="false"
        >
          <SidebarMenu v-if="menuTree.length" :menus="menuTree" @select="handleMenuSelect" />
          <div v-else-if="loading" class="menu-loading">菜单加载中…</div>
          <div v-else class="menu-loading">暂无可用菜单</div>
        </el-menu>
      </el-scrollbar>
    </el-aside>

    <el-container>
      <!-- 顶栏 -->
      <el-header class="header">
        <div class="header-title">{{ selectedMenu ? selectedMenuTitle : '首页' }}</div>
        <el-dropdown @command="handleCommand">
          <span class="user-info">
            <el-avatar :size="30" :icon="UserFilled" />
            <span class="user-name">{{ user?.nickname || user?.username || '用户' }}</span>
            <el-icon><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="logout">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </el-header>

      <!-- 内容区 -->
      <el-main class="main">
        <!-- 已实现功能的菜单 → 渲染对应页面 -->
        <component :is="currentPage" v-if="selectedMenu && currentPage" class="menu-page" />
        <!-- 其余菜单 → 占位 -->
        <el-card v-else class="content-card" shadow="never">
          <el-empty v-if="!selectedMenu" description="请从左侧菜单选择功能" />
          <el-result v-else icon="info" title="仅展示故障诊断功能，其他功能暂未开放">
            <template #sub-title>
              <p>当前菜单：「{{ selectedMenuTitle }}」</p>
            </template>
          </el-result>
        </el-card>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { UserFilled, ArrowDown } from '@element-plus/icons-vue'
import request from '../api'
import { getUser, clearAuth } from '../utils/auth'
import SidebarMenu from '../components/SidebarMenu.vue'
import EquipmentAssets from './EquipmentAssets.vue'
import FaultApplication from './FaultApplication.vue'
import RepairConfig from './repairConfig/RepairConfig.vue'
import RepairOrder from './RepairOrder.vue'

const router = useRouter()
const user = getUser()
const loading = ref(true)
const menuTree = ref([])
const selectedMenu = ref(null)

// 菜单名 → 页面组件注册表：后端菜单数据中 name 对应的已实现页面
const pageRegistry = {
  equipmentAssets: EquipmentAssets,
  faultApplication: FaultApplication,
  repairConfig: RepairConfig,
  repairOrder: RepairOrder,
}

const activeMenuId = computed(() => (selectedMenu.value ? String(selectedMenu.value.id) : ''))
const selectedMenuTitle = computed(() => selectedMenu.value?.meta?.title || selectedMenu.value?.name)
const currentPage = computed(() =>
  selectedMenu.value ? pageRegistry[selectedMenu.value.name] || null : null
)

// 将接口返回的扁平菜单列表（parent 指向父级 id）构建为树
function buildMenuTree(menus) {
  const visible = menus.filter((m) => m.meta?.showLink !== false)
  const map = new Map()
  visible.forEach((m) => map.set(m.id, { ...m, children: [] }))

  const roots = []
  map.forEach((node) => {
    if (node.parent && map.has(node.parent)) {
      map.get(node.parent).children.push(node)
    } else {
      roots.push(node)
    }
  })

  const sortByRank = (list) => {
    list.sort((a, b) => (a.meta?.rank ?? 0) - (b.meta?.rank ?? 0))
    list.forEach((n) => sortByRank(n.children))
  }
  sortByRank(roots)
  return roots
}

async function loadMenus() {
  loading.value = true
  try {
    const res = await request.get('/rbac/routes')
    menuTree.value = buildMenuTree(res.data || [])
  } catch {
    // 错误提示已由拦截器统一处理
  } finally {
    loading.value = false
  }
}

function handleMenuSelect(menu) {
  selectedMenu.value = menu
}

async function handleCommand(command) {
  if (command !== 'logout') return
  try {
    await request.post('/auth/logout')
  } catch {
    // 登出失败不阻塞本地退出
  }
  clearAuth()
  ElMessage.success('已退出登录')
  router.push('/login')
}

onMounted(loadMenus)
</script>

<style scoped>
.layout {
  height: 100vh;
}
.sidebar {
  background-color: #304156;
  overflow: hidden;
}
.logo {
  height: 56px;
  line-height: 56px;
  text-align: center;
  color: #fff;
  font-size: 15px;
  font-weight: 600;
  background-color: #263445;
  white-space: nowrap;
  overflow: hidden;
}
.menu-loading {
  padding: 24px 0;
  text-align: center;
  color: #bfcbd9;
  font-size: 13px;
}
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
}
.header-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}
.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  color: #303133;
}
.user-name {
  font-size: 14px;
}
.main {
  background-color: #f0f2f5;
}
.menu-page {
  min-height: 100%;
}
.content-card {
  min-height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}
:deep(.content-card .el-card__body) {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
