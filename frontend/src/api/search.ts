import request from './request'

export function globalSearch(params: { q: string; label?: string; project?: string }) {
  return request.get('/api/v1/search', { params })
}
