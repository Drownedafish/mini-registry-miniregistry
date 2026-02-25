import request from './request'

export function getProjectRepositories(projectId: number, params?: any) {
  return request.get(`/api/v1/projects/${projectId}/repositories`, { params })
}

export function getRepositoryTags(repoName: string) {
  return request.get(`/api/v1/repositories/${repoName}/tags`)
}

export function deleteTag(repoName: string, tagName: string) {
  return request.delete(`/api/v1/repositories/${repoName}/tags/${tagName}`)
}

export function retagImage(repoName: string, data: any) {
  return request.post(`/api/v1/repositories/${repoName}/retag`, data)
}

export function uploadImage(formData: FormData, onProgress?: (percent: number) => void) {
  return request.post('/api/v1/repositories/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 600000,
    onUploadProgress: (e) => {
      if (e.total && onProgress) {
        onProgress(Math.round((e.loaded / e.total) * 100))
      }
    },
  })
}

export function getPullCommand(repoName: string, tagName: string) {
  return request.get(`/api/v1/repositories/${repoName}/pull-command`, {
    params: { tag_name: tagName },
  })
}
