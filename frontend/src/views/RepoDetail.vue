<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <el-breadcrumb separator="/">
          <el-breadcrumb-item :to="{ path: '/projects' }">项目管理</el-breadcrumb-item>
          <el-breadcrumb-item :to="{ path: `/projects/${projectName}` }">{{ projectName }}</el-breadcrumb-item>
          <el-breadcrumb-item>{{ repoShortName }}</el-breadcrumb-item>
        </el-breadcrumb>
        <h2 style="margin-top: 8px">{{ fullRepoName }}</h2>
      </div>
    </div>

    <el-card shadow="hover" style="margin-bottom: 20px">
      <div style="display: flex; align-items: center; gap: 12px">
        <code class="pull-cmd">docker pull {{ host }}/{{ fullRepoName }}:&lt;tag&gt;</code>
        <CopyButton :text="`docker pull ${host}/${fullRepoName}:latest`" />
      </div>
    </el-card>

    <el-table :data="tags" stripe v-loading="loading">
      <el-table-column prop="name" label="Tag" width="150">
        <template #default="{ row }">
          <el-tag>{{ row.name }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="大小" width="120">
        <template #default="{ row }">{{ formatSize(row.size_bytes) }}</template>
      </el-table-column>
      <el-table-column label="架构" width="120">
        <template #default="{ row }">{{ row.architecture ? `${row.os}/${row.architecture}` : '-' }}</template>
      </el-table-column>
      <el-table-column label="Pull 命令" min-width="300">
        <template #default="{ row }">
          <div style="display: flex; align-items: center; gap: 8px">
            <code style="font-size: 12px; color: #606266">{{ row.pull_command }}</code>
            <CopyButton :text="row.pull_command" />
          </div>
        </template>
      </el-table-column>
      <el-table-column label="Digest" width="200">
        <template #default="{ row }">
          <el-tooltip :content="row.digest" placement="top" v-if="row.digest">
            <span style="font-size: 12px; color: #909399; font-family: monospace">{{ row.digest?.substring(0, 19) }}...</span>
          </el-tooltip>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button text size="small" type="primary" @click="showRetag(row)">Retag</el-button>
          <el-popconfirm :title="`确定删除 ${row.name}？`" @confirm="handleDelete(row.name)">
            <template #reference>
              <el-button text size="small" type="danger">删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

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
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getRepositoryTags, deleteTag, retagImage } from '@/api/repositories'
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
  } catch {
    // 错误已由拦截器处理
  }
}

async function loadTags() {
  loading.value = true
  try {
    const data: any = await getRepositoryTags(fullRepoName)
    tags.value = data || []
  } catch {
    // 错误已由拦截器处理
  } finally {
    loading.value = false
  }
}

onMounted(loadTags)
</script>

<style lang="scss" scoped>
.pull-cmd {
  background: #f5f7fa;
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 14px;
  color: #606266;
}
</style>
