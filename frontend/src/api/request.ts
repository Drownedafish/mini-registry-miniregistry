import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

const request = axios.create({
  baseURL: '/',
  timeout: 60000,
})

request.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

request.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const requestUrl = String(error.config?.url || '')
    const isLoginRequest = /\/api\/v1\/auth\/login\/?$/.test(requestUrl) || /\/auth\/login\/?$/.test(requestUrl)
    const status = error.response?.status
    const message = error.response?.data?.detail || error.message

    if (status === 401) {
      if (isLoginRequest) {
        ElMessage.error(message || '用户名或密码错误')
      } else {
        localStorage.removeItem('token')
        localStorage.removeItem('username')
        router.push('/login')
        ElMessage.error('登录已过期，请重新登录')
      }
    } else {
      ElMessage.error(message || '请求失败')
    }
    return Promise.reject(error)
  }
)

export default request
