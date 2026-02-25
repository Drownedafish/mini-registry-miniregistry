import request from './request'

export function getStats() {
  return request.get('/api/v1/system/stats')
}

export function triggerGC() {
  return request.post('/api/v1/system/gc')
}

export function getLogs(params?: any) {
  return request.get('/api/v1/system/logs', { params })
}
