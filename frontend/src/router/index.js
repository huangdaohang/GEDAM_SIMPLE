import { createRouter, createWebHistory } from 'vue-router'
import { getToken } from '../utils/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'login', component: () => import('../views/Login.vue') },
    { path: '/', name: 'layout', component: () => import('../views/Layout.vue') },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

// 未登录 → 登录页；已登录 → 不进登录页
router.beforeEach((to) => {
  const loggedIn = !!getToken()
  if (to.name !== 'login' && !loggedIn) return { name: 'login' }
  if (to.name === 'login' && loggedIn) return { name: 'layout' }
  return true
})

export default router
