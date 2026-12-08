import axios from 'axios'
import { ElMessage } from 'element-plus'
import { getToken, getRefreshToken, setToken, clearAuth } from '../utils/auth'
import router from '../router'

const request = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

// 请求拦截：自动携带 JWT
request.interceptors.request.use((config) => {
  const token = getToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 刷新 token（并发请求共享同一次刷新）
let refreshingPromise = null
function refreshAccessToken() {
  if (!refreshingPromise) {
    refreshingPromise = request
      .post('/auth/token/refresh', { refresh: getRefreshToken() })
      .then((body) => {
        if (body.code === 200 && body.data?.accessToken) {
          setToken(body.data)
          return body.data.accessToken
        }
        throw new Error(body.msg || '刷新失败')
      })
      .finally(() => {
        refreshingPromise = null
      })
  }
  return refreshingPromise
}

// 响应拦截：统一处理业务码与登录过期
request.interceptors.response.use(
  (res) => {
    const body = res.data
    if (body.code !== 200) {
      ElMessage.error(body.msg || '请求失败')
      return Promise.reject(new Error(body.msg || '请求失败'))
    }
    return body
  },
  async (error) => {
    const { response, config } = error

    // 权限校验失败（多为 token 失效）→ 尝试刷新后重试一次
    if (response?.data?.code === 403 && !config?._retried && getRefreshToken()) {
      config._retried = true
      try {
        const token = await refreshAccessToken()
        config.headers.Authorization = `Bearer ${token}`
        return request(config)
      } catch {
        clearAuth()
        ElMessage.error('登录已过期，请重新登录')
        router.push('/login')
        return Promise.reject(error)
      }
    }

    ElMessage.error(response?.data?.msg || error.message || '网络错误')
    return Promise.reject(error)
  }
)

export default request
