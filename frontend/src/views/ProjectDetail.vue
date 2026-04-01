<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <el-breadcrumb separator="/">
          <el-breadcrumb-item :to="{ path: '/projects' }">项目管理</el-breadcrumb-item>
          <el-breadcrumb-item>{{ project?.display_name || projectName }}</el-breadcrumb-item>
        </el-breadcrumb>
        <h2 class="detail-title">{{ project?.display_name || projectName }}</h2>
        <p v-if="project?.description" class="page-subtitle">{{ project.description }}</p>
      </div>
      <div class="header-actions">
        <el-popconfirm
          v-if="selectedRepos.length"
          :title="`确定删除选中的 ${selectedRepos.length} 个仓库及其所有 Tag？`"
          @confirm="handleBatchDeleteRepos"
        >
          <template #reference>
            <el-button type="danger" :loading="batchDeletingRepos">
              <el-icon><Delete /></el-icon> 批量删除 ({{ selectedRepos.length }})
            </el-button>
          </template>
        </el-popconfirm>
        <el-button :disabled="!selectedRepos.length" @click="openExportDialog">
          <el-icon><Download /></el-icon> 批量下载 ({{ selectedRepos.length }})
        </el-button>
        <el-button type="primary" @click="uploadVisible = true">
          <el-icon><Upload /></el-icon> 上传镜像
        </el-button>
      </div>
    </div>

    <el-card shadow="never" class="push-card">
      <div class="push-card-inner">
        <div class="push-card-icon">
          <el-icon :size="20"><Promotion /></el-icon>
        </div>
        <div class="push-card-content">
          <div class="push-card-title">Docker Push 命令</div>
          <div class="code-block push-code">
            <code>docker tag &lt;本地镜像&gt; {{ host }}/{{ projectName }}/&lt;镜像名&gt;:&lt;标签&gt;</code>
            <br/>
            <code>docker push {{ host }}/{{ projectName }}/&lt;镜像名&gt;:&lt;标签&gt;</code>
          </div>
        </div>
      </div>
    </el-card>

    <el-card shadow="never" class="repo-list-card" body-style="padding: 0">
      <template #header>
        <div class="card-title">
          <el-icon :size="18" color="#3b82f6"><Box /></el-icon>
          <span>镜像仓库</span>
          <el-tag size="small" round type="info" class="repo-count-tag">{{ repositories.length }}</el-tag>
        </div>
      </template>
      <el-table :data="repositories" v-loading="loading" @selection-change="handleSelectionChange"
        :header-cell-style="{ background: '#f8fafc', color: '#475569', fontWeight: 600 }">
        <el-table-column type="selection" width="45" />
        <el-table-column label="镜像仓库" min-width="200">
          <template #default="{ row }">
            <router-link :to="`/projects/${projectName}/${row.short_name}`" class="repo-link">
              <div class="repo-icon"><el-icon :size="16"><Box /></el-icon></div>
              <div>
                <div class="repo-name">{{ row.short_name }}</div>
                <div class="repo-full">{{ row.name }}</div>
              </div>
            </router-link>
          </template>
        </el-table-column>
        <el-table-column prop="tag_count" label="Tags" width="80" align="center">
          <template #default="{ row }">
            <el-tag size="small" round>{{ row.tag_count }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="总大小" width="120">
          <template #default="{ row }">
            <span class="table-muted">{{ formatSize(row.total_size) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="更新时间" width="180">
          <template #default="{ row }">
            <span class="table-light">{{ formatDate(row.updated_at) }}</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <EmptyState v-if="!loading && !repositories.length" description="该项目下暂无镜像，通过 docker push 或上传 tar 包添加" />

    <!-- 上传弹窗 -->
    <el-dialog v-model="uploadVisible" title="上传镜像包" width="600px" :close-on-click-modal="!uploading">
      <el-form label-width="80px">
        <el-form-item label="Tag">
          <el-input v-model="uploadForm.tag" placeholder="latest（对所有文件统一设置）" />
        </el-form-item>
        <el-form-item label="镜像包">
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            multiple
            accept=".tar,.tar.gz"
            :on-change="handleFilesChange"
            :on-remove="handleFilesRemove"
            :file-list="fileList"
            :disabled="uploading"
          >
            <el-button :disabled="uploading">选择 .tar / .tar.gz 文件（支持多选）</el-button>
            <template #tip>
              <div class="upload-tip">
                支持批量上传，镜像名称从 tar 包自动检测
              </div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>

      <!-- 上传进度列表 -->
      <div v-if="uploadTasks.length" class="upload-list">
        <div v-for="(task, idx) in uploadTasks" :key="idx" class="upload-task-item">
          <div class="upload-task-name">
            <el-icon v-if="task.status === 'success'" color="#67c23a"><CircleCheckFilled /></el-icon>
            <el-icon v-else-if="task.status === 'error'" color="#f56c6c"><CircleCloseFilled /></el-icon>
            <el-icon v-else-if="task.status === 'processing'" color="#e6a23c" class="is-loading"><Loading /></el-icon>
            <el-icon v-else color="#909399"><Document /></el-icon>
            <span>{{ task.filename }}</span>
          </div>
          <div class="upload-task-progress">
            <el-progress
              v-if="task.status === 'uploading' || task.status === 'processing'"
              :percentage="task.progress"
              :status="task.progress === 100 ? undefined : undefined"
              :stroke-width="6"
              style="flex: 1"
            />
            <span v-if="task.status === 'processing'" class="upload-task-hint">服务端处理中...</span>
            <span v-else-if="task.status === 'success'" class="upload-task-hint upload-task-success">{{ task.result || '上传成功' }}</span>
            <span v-else-if="task.status === 'error'" class="upload-task-hint upload-task-error">{{ task.error || '上传失败' }}</span>
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="uploadVisible = false" :disabled="uploading">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="handleBatchUpload" :disabled="!pendingFiles.length">
          上传 {{ pendingFiles.length ? `(${pendingFiles.length} 个文件)` : '' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 批量下载弹窗 -->
    <el-dialog v-model="exportVisible" title="选择要下载的镜像" width="600px">
      <p class="export-tip">
        勾选要导出的 Tag，下载为 tar.gz 包（可直接 docker load 导入）
      </p>
      <div v-loading="exportLoading">
        <div v-for="repo in exportRepos" :key="repo.name" class="export-repo-section">
          <div class="export-repo-header">
            <el-checkbox
              :model-value="isRepoAllSelected(repo)"
              :indeterminate="isRepoIndeterminate(repo)"
              @change="(val: boolean) => toggleRepo(repo, val)"
            >
              <span class="repo-short-name">{{ repo.short_name }}</span>
              <el-tag size="small" round type="info" class="repo-tag-count">{{ repo.tags.length }} tags</el-tag>
            </el-checkbox>
          </div>
          <el-checkbox-group v-model="repo.selectedTags" class="repo-tag-group">
            <el-checkbox v-for="t in repo.tags" :key="t" :label="t" :value="t">
              <span>{{ t }}</span>
            </el-checkbox>
          </el-checkbox-group>
        </div>
      </div>
      <template #footer>
        <span class="footer-meta">
          已选 {{ totalSelectedCount }} 个镜像
        </span>
        <el-button @click="exportVisible = false">取消</el-button>
        <el-button type="primary" :loading="exporting" :disabled="totalSelectedCount === 0" @click="handleExport">
          <el-icon><Download /></el-icon> 下载
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getProjects } from '@/api/projects'
import { getProjectRepositories, uploadImage, getRepositoryTags, exportBatchImages, batchDeleteRepos } from '@/api/repositories'
import EmptyState from '@/components/EmptyState.vue'

const route = useRoute()
const projectName = route.params.name as string
const host = window.location.host

const project = ref<any>(null)
const repositories = ref<any[]>([])
const loading = ref(true)
const uploadVisible = ref(false)
const uploading = ref(false)
const selectedRepos = ref<any[]>([])

const batchDeletingRepos = ref(false)

const exportVisible = ref(false)
const exportLoading = ref(false)
const exporting = ref(false)
const exportRepos = ref<{ name: string; short_name: string; tags: string[]; selectedTags: string[] }[]>([])

const uploadForm = reactive({ tag: 'latest' })
const pendingFiles = ref<File[]>([])
const fileList = ref<any[]>([])
const uploadRef = ref<any>(null)

interface UploadTask {
  filename: string
  progress: number
  status: 'pending' | 'uploading' | 'processing' | 'success' | 'error'
  result?: string
  error?: string
}
const uploadTasks = ref<UploadTask[]>([])

function formatSize(bytes: number): string {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  const i = Math.floor(Math.log(bytes) / Math.log(1024))
  return (bytes / Math.pow(1024, i)).toFixed(1) + ' ' + units[i]
}

function formatDate(d: string | null) {
  if (!d) return '-'
  return new Date(d).toLocaleString('zh-CN')
}

function handleFilesChange(file: any, files: any[]) {
  pendingFiles.value = files.map((f: any) => f.raw)
  fileList.value = files
}

function handleFilesRemove(_file: any, files: any[]) {
  pendingFiles.value = files.map((f: any) => f.raw)
  fileList.value = files
}

function handleSelectionChange(rows: any[]) {
  selectedRepos.value = rows
}

const totalSelectedCount = computed(() =>
  exportRepos.value.reduce((sum, r) => sum + r.selectedTags.length, 0)
)

function isRepoAllSelected(repo: any) {
  return repo.tags.length > 0 && repo.selectedTags.length === repo.tags.length
}

function isRepoIndeterminate(repo: any) {
  return repo.selectedTags.length > 0 && repo.selectedTags.length < repo.tags.length
}

function toggleRepo(repo: any, val: boolean) {
  repo.selectedTags = val ? [...repo.tags] : []
}

async function handleBatchDeleteRepos() {
  batchDeletingRepos.value = true
  try {
    const names = selectedRepos.value.map((r: any) => r.name)
    const res: any = await batchDeleteRepos(names)
    ElMessage.success(res.message || '删除完成')
    selectedRepos.value = []
    await loadData()
  } catch { /* handled */ } finally {
    batchDeletingRepos.value = false
  }
}

async function openExportDialog() {
  exportVisible.value = true
  exportLoading.value = true
  exportRepos.value = []

  try {
    const results = await Promise.all(
      selectedRepos.value.map(async (repo: any) => {
        const tagsData: any = await getRepositoryTags(repo.name)
        const tagNames = (tagsData || []).map((t: any) => t.name)
        return {
          name: repo.name,
          short_name: repo.short_name,
          tags: tagNames,
          selectedTags: [...tagNames],
        }
      })
    )
    exportRepos.value = results
  } catch {
    ElMessage.error('获取 Tag 信息失败')
  } finally {
    exportLoading.value = false
  }
}

async function handleExport() {
  const images: { repo_name: string; tag: string }[] = []
  for (const repo of exportRepos.value) {
    for (const tag of repo.selectedTags) {
      images.push({ repo_name: repo.name, tag })
    }
  }
  if (!images.length) return

  exporting.value = true
  try {
    await exportBatchImages(images)
    ElMessage.success('下载已开始')
    exportVisible.value = false
  } catch (e: any) {
    ElMessage.error(e.message || '导出失败')
  } finally {
    exporting.value = false
  }
}

async function handleBatchUpload() {
  if (!pendingFiles.value.length) {
    ElMessage.warning('请选择文件')
    return
  }

  uploading.value = true
  uploadTasks.value = pendingFiles.value.map(f => ({
    filename: f.name,
    progress: 0,
    status: 'pending' as const,
  }))

  let successCount = 0
  let failCount = 0

  for (let i = 0; i < pendingFiles.value.length; i++) {
    const file = pendingFiles.value[i]
    const task = uploadTasks.value[i]
    task.status = 'uploading'

    const formData = new FormData()
    formData.append('file', file)
    formData.append('project_name', projectName)
    formData.append('tag', uploadForm.tag || 'latest')

    try {
      await uploadImage(formData, (percent) => {
        task.progress = percent
        if (percent >= 100) {
          task.status = 'processing'
        }
      })
      task.status = 'success'
      task.result = '导入成功'
      successCount++
    } catch (e: any) {
      task.status = 'error'
      task.error = e?.response?.data?.detail || e.message || '上传失败'
      failCount++
    }
  }

  uploading.value = false

  if (successCount > 0) {
    ElMessage.success(`上传完成：成功 ${successCount}${failCount > 0 ? `，失败 ${failCount}` : ''}`)
    await loadData()
  } else {
    ElMessage.error('全部上传失败')
  }

  setTimeout(() => {
    if (!uploading.value && failCount === 0) {
      uploadVisible.value = false
      pendingFiles.value = []
      fileList.value = []
      uploadTasks.value = []
      if (uploadRef.value) uploadRef.value.clearFiles()
    }
  }, 1500)
}

async function loadData() {
  loading.value = true
  try {
    const projectsData: any = await getProjects({ q: projectName, page: 1, page_size: 1 })
    const found = projectsData.items?.find((p: any) => p.name === projectName)
    if (found) {
      project.value = found
      const reposData: any = await getProjectRepositories(found.id)
      repositories.value = reposData.items || []
    }
  } catch { /* handled */ } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.detail-title {
  margin-top: 8px;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.push-code {
  margin-top: 10px;
}

.repo-list-card {
  margin-top: 20px;
}

.repo-count-tag {
  margin-left: 4px;
}

.table-muted {
  color: $text-regular;
  font-size: 13px;
}

.table-light {
  color: $text-secondary;
  font-size: 13px;
}

.upload-tip {
  color: $text-secondary;
  font-size: 12px;
  margin-top: 4px;
}

.upload-list {
  margin-top: 8px;
}

.upload-task-success {
  color: #67c23a;
}

.upload-task-error {
  color: #f56c6c;
}

.export-tip {
  color: $text-secondary;
  margin-bottom: 16px;
  font-size: 13px;
}

.repo-short-name {
  font-weight: 600;
  color: $text-primary;
}

.repo-tag-count {
  margin-left: 8px;
}

.repo-tag-group {
  padding-left: 24px;
}

.footer-meta {
  color: $text-secondary;
  font-size: 12px;
  float: left;
  line-height: 32px;
}

.page-subtitle {
  color: #94a3b8;
  font-size: 13px;
  margin-top: 4px;
}

.push-card {
  :deep(.el-card__body) {
    padding: 0;
  }
}

.push-card-inner {
  display: flex;
  gap: 16px;
  padding: 20px;
}

.push-card-icon {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  background: #eff6ff;
  color: #3b82f6;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.push-card-title {
  font-weight: 700;
  color: #0f172a;
  font-size: 15px;
}

.push-card-content {
  flex: 1;
  min-width: 0;
}

.repo-link {
  display: flex;
  align-items: center;
  gap: 10px;
  color: inherit;
  text-decoration: none;

  &:hover .repo-name { color: #3b82f6; }
}

.repo-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  background: #f1f5f9;
  color: #64748b;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.repo-name {
  font-weight: 600;
  color: #0f172a;
  font-size: 14px;
  transition: color 0.2s;
}

.repo-full {
  font-size: 12px;
  color: #94a3b8;
  font-family: monospace;
  margin-top: 1px;
}

.export-repo-section {
  margin-bottom: 16px;
  padding: 14px;
  background: #f8fafc;
  border-radius: 10px;
  border: 1px solid #e2e8f0;
}

.export-repo-header {
  margin-bottom: 8px;
}

.upload-task-item {
  padding: 10px 12px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  margin-bottom: 8px;
  background: #f8fafc;
}

.upload-task-name {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 500;
  color: #334155;
  margin-bottom: 6px;
}

.upload-task-progress {
  display: flex;
  align-items: center;
  gap: 10px;
}

.upload-task-hint {
  font-size: 12px;
  color: #e6a23c;
  white-space: nowrap;
  flex-shrink: 0;
}
</style>
