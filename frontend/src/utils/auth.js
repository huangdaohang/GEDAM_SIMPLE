const ACCESS_KEY = 'gedam_access_token'
const REFRESH_KEY = 'gedam_refresh_token'
const USER_KEY = 'gedam_user'

export function getToken() {
  return localStorage.getItem(ACCESS_KEY)
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY)
}

export function getUser() {
  const raw = localStorage.getItem(USER_KEY)
  return raw ? JSON.parse(raw) : null
}

// tokenData: 登录/刷新接口返回的 data（含 accessToken、refreshToken）
export function setToken(tokenData) {
  localStorage.setItem(ACCESS_KEY, tokenData.accessToken)
  localStorage.setItem(REFRESH_KEY, tokenData.refreshToken)
}

export function setUser(user) {
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function clearAuth() {
  localStorage.removeItem(ACCESS_KEY)
  localStorage.removeItem(REFRESH_KEY)
  localStorage.removeItem(USER_KEY)
}
