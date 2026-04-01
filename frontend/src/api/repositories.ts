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

export function batchDeleteTags(items: { repo_name: string; tag: string }[]) {
  return request.post('/api/v1/repositories/batch-delete', items)
}

export function batchDeleteRepos(repoNames: string[]) {
  return request.post('/api/v1/repositories/batch-delete-repos', repoNames)
}

export function getPullCommand(repoName: string, tagName: string) {
  return request.get(`/api/v1/repositories/${repoName}/pull-command`, {
    params: { tag_name: tagName },
  })
}

export function exportImage(repoName: string, tagName: string) {
  const token = localStorage.getItem('token')
  const url = `/api/v1/repositories/${repoName}/tags/${tagName}/export`
  return _downloadFile(url, `${repoName.replace(/\//g, '_')}_${tagName}.tar.gz`, token)
}

export function exportBatchImages(images: { repo_name: string; tag: string }[]) {
  const token = localStorage.getItem('token')
  return _downloadFilePost('/api/v1/repositories/export-batch', images, token,
    images.length === 1
      ? `${images[0].repo_name.replace(/\//g, '_')}_${images[0].tag}.tar.gz`
      : `images-batch-${images.length}.tar.gz`
  )
}

async function _downloadFile(url: string, filename: string, token: string | null) {
  const resp = await fetch(url, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: '下载失败' }))
    throw new Error(err.detail || '下载失败')
  }
  const blob = await resp.blob()
  await _saveBlob(blob, filename)
}

async function _downloadFilePost(url: string, body: any, token: string | null, filename: string) {
  const resp = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
  })
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: '下载失败' }))
    throw new Error(err.detail || '下载失败')
  }
  const blob = await resp.blob()
  await _saveBlob(blob, filename)
}

async function _saveBlob(blob: Blob, filename: string) {
  // 优先使用 File System Access API（Chrome/Edge 弹出"另存为"对话框）
  if ('showSaveFilePicker' in window) {
    try {
      const handle = await (window as any).showSaveFilePicker({
        suggestedName: filename,
        types: [{
          description: 'Docker 镜像包',
          accept: { 'application/gzip': ['.tar.gz'] },
        }],
      })
      const writable = await handle.createWritable()
      await writable.write(blob)
      await writable.close()
      return
    } catch (e: any) {
      if (e.name === 'AbortError') return
      // 其他错误 fallback 到传统方式
    }
  }

  // Fallback: 传统下载
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(a.href)
}
