<template>
  <template v-for="menu in menus" :key="menu.id">
    <!-- 有子菜单 → 折叠分组 -->
    <el-sub-menu v-if="menu.children && menu.children.length" :index="String(menu.id)">
      <template #title>
        <el-icon><component :is="resolveIcon(menu.meta?.icon)" /></el-icon>
        <span>{{ menuTitle(menu) }}</span>
      </template>
      <SidebarMenu :menus="menu.children" @select="$emit('select', $event)" />
    </el-sub-menu>
    <!-- 叶子菜单 → 可点击 -->
    <el-menu-item v-else :index="String(menu.id)" @click="$emit('select', menu)">
      <el-icon><component :is="resolveIcon(menu.meta?.icon)" /></el-icon>
      <span>{{ menuTitle(menu) }}</span>
    </el-menu-item>
  </template>
</template>

<script setup>
import { resolveIcon } from '../utils/icons'

defineProps({ menus: { type: Array, required: true } })
defineEmits(['select'])

function menuTitle(menu) {
  return menu.meta?.title || menu.name || '未命名菜单'
}
</script>
