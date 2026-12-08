import * as ElementPlusIconsVue from '@element-plus/icons-vue'

const iconNames = new Set(Object.keys(ElementPlusIconsVue))

// 根据后端菜单数据中的 meta.icon 名称解析图标组件名，
// 后端格式为 "ep:setting"（Element Plus 图标）/ "ri:xxx"（Remix 图标，暂未引入，回退通用图标），
// 未配置或无法识别时回退为通用图标
export function resolveIcon(icon) {
  if (!icon) return 'Menu'
  const name = icon.startsWith('ep:') ? icon.slice(3) : icon
  return iconNames.has(name) ? name : 'Menu'
}
