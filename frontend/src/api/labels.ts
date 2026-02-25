import request from './request'

export function getLabels() {
  return request.get('/api/v1/labels')
}

export function createLabel(data: any) {
  return request.post('/api/v1/labels', data)
}

export function updateLabel(id: number, data: any) {
  return request.put(`/api/v1/labels/${id}`, data)
}

export function deleteLabel(id: number) {
  return request.delete(`/api/v1/labels/${id}`)
}
