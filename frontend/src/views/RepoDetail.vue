<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <el-breadcrumb separator="/">
          <el-breadcrumb-item :to="{ path: '/projects' }">项目管理</el-breadcrumb-item>
          <el-breadcrumb-item :to="{ path: `/projects/${projectName}` }">{{ projectName }}</el-breadcrumb-item>
          <el-breadcrumb-item>{{ repoShortName }}</el-breadcrumb-item>
        </el-breadcrumb>
        <h2 class="detail-title">{{ fullRepoName }}</h2>
      </div>
    </div>

    <el-card shadow="never" class="pull-card">
      <div class="pull-bar">
        <div class="pull-icon">
          <el-icon :size="18"><Download /></el-icon>
        </div>
        <div class="code-block pull-command">
          <code>docker pull {{ host }}/{{ fullRepoName }}:&lt;tag&gt;</code>
        </div>
        <CopyButton :text="`docker pull ${host}/${fullRepoName}:latest`" />
      </div>
    </el-card>

    <el-card shadow="never" body-style="padding: 0">
      <template #header>
        <div class="tags-header">
          <div class="card-title">
            <el-icon :size="18" color="#3b82f6"><PriceTag /></el-icon>
            <span>镜像 Tags</span>
            <el-tag size="small" round type="info" class="tags-count">{{ tags.length }}</el-tag>
          </div>
          <el-popconfirm
            v-if="selectedTags.length"
            :title="`确定删除选中的 ${selectedTags.length} 个 Tag？`"
            @confirm="handleBatchDelete"
          >
            <template #reference>
              <el-button type="danger" size="small" :loading="batchDeleting">
                <el-icon><Delete /></el-icon> 批量删除 ({{ selectedTags.length }})
              </el-button>
            </template>
          </el-popconfirm>
        </div>
      </template>
      <el-table :data="tags" v-loading="loading" @selection-change="handleTagSelection"
        :header-cell-style="{ background: '#f8fafc', color: '#475569', fontWeight: 600 }">
        <el-table-column type="selection" width="45" />
        <el-table-column label="Tag" width="150">
          <template #default="{ row }">
            <el-tag effect="plain" round>{{ row.name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="大小" width="110">
          <template #default="{ row }">
            <span class="table-muted">{{ formatSize(row.size_bytes) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="架构" width="120">
          <template #default="{ row }">
            <span v-if="row.architecture" class="table-muted">{{ row.os }}/{{ row.architecture }}</span>
            <span v-else class="table-empty">-</span>
          </template>
        </el-table-column>
        <el-table-column label="Pull 命令" min-width="300">
          <template #default="{ row }">
            <div class="pull-cell">
              <code class="pull-cmd-inline">{{ row.pull_command }}</code>
              <CopyButton :text="row.pull_command" />
            </div>
          </template>
        </el-table-column>
        <el-table-column label="Digest" width="180">
          <template #default="{ row }">
            <el-tooltip :content="row.digest" placement="top" v-if="row.digest">
              <span class="digest-text">{{ row.digest?.substring(0, 19) }}...</span>
            </el-tooltip>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="230" fixed="right">
          <template #default="{ row }">
            <el-button text size="small" @click="handleExport(row.name)" :loading="row._exporting">
              <el-icon><Download /></el-icon> 下载
            </el-button>
            <el-button text size="small" type="primary" @click="showRetag(row)">Retag</el-button>
            <el-popconfirm :title="`确定删除 ${row.name}？`" @confirm="handleDelete(row.name)">
              <template #reference>
                <el-button text size="small" type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <EmptyState v-if="!loading && !tags.length" description="该镜像仓库暂无 Tag" />

    <!-- Retag 弹窗 -->
    <el-dialog v-model="retagVisible" title="重新打 Tag" width="450px">
      <el-form label-width="100px">
        <el-form-item label="源 Tag">
          <el-input :model-value="retagForm.source_tag" disabled />
        </el-form-item>
        <el-form-item label="新仓库名">
          <el-input v-model="retagForm.new_name" placeholder="例如 myproject/newname" />
        </el-form-item>
        <el-form-item label="新 Tag">
          <el-input v-model="retagForm.new_tag" placeholder="例如 v2.0" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="retagVisible = false">取消</el-button>
        <el-button type="primary" :loading="retagging" @click="handleRetag">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getRepositoryTags, deleteTag, retagImage, exportImage, batchDeleteTags } from '@/api/repositories'
import CopyButton from '@/components/CopyButton.vue'
import EmptyState from '@/components/EmptyState.vue'

const route = useRoute()
const projectName = route.params.name as string
const repoParam = route.params.repo
const repoShortName = Array.isArray(repoParam) ? repoParam.join('/') : repoParam
const fullRepoName = `${projectName}/${repoShortName}`
const host = window.location.host

const tags = ref<any[]>([])
const loading = ref(true)
const retagVisible = ref(false)
const retagging = ref(false)
const selectedTags = ref<any[]>([])
const batchDeleting = ref(false)

const retagForm = reactive({ source_tag: '', new_name: fullRepoName, new_tag: '' })

function formatSize(bytes: number): string {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  const i = Math.floor(Math.log(bytes) / Math.log(1024))
  return (bytes / Math.pow(1024, i)).toFixed(1) + ' ' + units[i]
}

function showRetag(tag: any) {
  retagForm.source_tag = tag.name
  retagForm.new_name = fullRepoName
  retagForm.new_tag = ''
  retagVisible.value = true
}

function handleTagSelection(rows: any[]) {
  selectedTags.value = rows
}

async function handleBatchDelete() {
  batchDeleting.value = true
  try {
    const items = selectedTags.value.map((t: any) => ({ repo_name: fullRepoName, tag: t.name }))
    const res: any = await batchDeleteTags(items)
    ElMessage.success(res.message || `删除完成`)
    selectedTags.value = []
    await loadTags()
  } catch { /* handled */ } finally {
    batchDeleting.value = false
  }
}

async function handleExport(tagName: string) {
  const tag = tags.value.find((t: any) => t.name === tagName)
  if (tag) tag._exporting = true
  try {
    await exportImage(fullRepoName, tagName)
    ElMessage.success('下载已开始')
  } catch (e: any) {
    ElMessage.error(e.message || '导出失败')
  } finally {
    if (tag) tag._exporting = false
  }
}

async function handleRetag() {
  if (!retagForm.new_name || !retagForm.new_tag) {
    ElMessage.warning('请填写完整信息')
    return
  }
  retagging.value = true
  try {
    await retagImage(fullRepoName, retagForm)
    ElMessage.success('Retag 成功')
    retagVisible.value = false
    await loadTags()
  } finally {
    retagging.value = false
  }
}

async function handleDelete(tagName: string) {
  try {
    await deleteTag(fullRepoName, tagName)
    ElMessage.success('Tag 已删除')
    await loadTags()
  } catch { /* handled */ }
}

async function loadTags() {
  loading.value = true
  try {
    const data: any = await getRepositoryTags(fullRepoName)
    tags.value = data || []
  } catch { /* handled */ } finally {
    loading.value = false
  }
}

onMounted(loadTags)
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.detail-title {
  margin-top: 8px;
}

.pull-card {
  margin-bottom: 20px;
}

.pull-bar {
  display: flex;
  align-items: center;
  gap: 12px;
}

.pull-command {
  flex: 1;
  margin: 0;
  padding: 12px 16px;
}

.tags-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.tags-count {
  margin-left: 4px;
}

.table-muted {
  color: $text-regular;
  font-size: 13px;
}

.table-empty {
  color: #cbd5e1;
}

.pull-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.pull-icon {
  width: 38px;
  height: 38px;
  border-radius: 8px;
  background: #f0fdf4;
  color: #10b981;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.pull-cmd-inline {
  font-size: 12px;
  color: #64748b;
  font-family: 'SF Mono', 'Consolas', monospace;
  background: #f8fafc;
  padding: 4px 8px;
  border-radius: 4px;
}

.digest-text {
  font-size: 12px;
  color: #94a3b8;
  font-family: monospace;
}
</style>
