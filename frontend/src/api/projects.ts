import request from './request'

export function getProjects(params?: any) {
  return request.get('/api/v1/projects', { params })
}

export function getProject(id: number) {
  return request.get(`/api/v1/projects/${id}`)
}

export function createProject(data: any) {
  return request.post('/api/v1/projects', data)
}

export function updateProject(id: number, data: any) {
  return request.put(`/api/v1/projects/${id}`, data)
}

export function deleteProject(id: number) {
  return request.delete(`/api/v1/projects/${id}`)
}

export function batchDeleteProjects(ids: number[]) {
  return request.post('/api/v1/projects/batch-delete', ids)
}
