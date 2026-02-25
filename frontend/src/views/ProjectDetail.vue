<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <el-breadcrumb separator="/">
          <el-breadcrumb-item :to="{ path: '/projects' }">项目管理</el-breadcrumb-item>
          <el-breadcrumb-item>{{ project?.display_name || projectName }}</el-breadcrumb-item>
        </el-breadcrumb>
        <h2 style="margin-top: 8px">{{ project?.display_name || projectName }}</h2>
        <p style="color: #909399; font-size: 13px; margin-top: 4px">{{ project?.description || '' }}</p>
      </div>
      <el-button type="primary" @click="uploadVisible = true">
        <el-icon><Upload /></el-icon> 上传镜像
      </el-button>
    </div>

    <el-card shadow="hover" style="margin-bottom: 20px">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center">
          <span style="font-weight: 600">Docker Push 命令</span>
        </div>
      </template>
      <div class="code-block">
        <code>docker tag &lt;本地镜像&gt; {{ host }}/{{ projectName }}/&lt;镜像名&gt;:&lt;标签&gt;</code>
        <br/>
        <code>docker push {{ host }}/{{ projectName }}/&lt;镜像名&gt;:&lt;标签&gt;</code>
      </div>
    </el-card>

    <el-table :data="repositories" stripe v-loading="loading">
      <el-table-column label="镜像仓库" min-width="200">
        <template #default="{ row }">
          <router-link :to="`/projects/${projectName}/${row.short_name}`" class="repo-link">
            <el-icon><Box /></el-icon> {{ row.short_name }}
          </router-link>
        </template>
      </el-table-column>
      <el-table-column prop="tag_count" label="Tags" width="100" />
      <el-table-column label="总大小" width="120">
        <template #default="{ row }">{{ formatSize(row.total_size) }}</template>
      </el-table-column>
      <el-table-column label="更新时间" width="180">
        <template #default="{ row }">{{ formatDate(row.updated_at) }}</template>
      </el-table-column>
    </el-table>

    <EmptyState v-if="!loading && !repositories.length" description="该项目下暂无镜像，通过 docker push 或上传 tar 包添加" />

    <!-- 上传弹窗 -->
    <el-dialog v-model="uploadVisible" title="上传镜像包" width="500px">
      <el-form label-width="80px">
        <el-form-item label="镜像名称">
          <el-input v-model="uploadForm.image_name" placeholder="留空则自动检测" />
        </el-form-item>
        <el-form-item label="Tag">
          <el-input v-model="uploadForm.tag" placeholder="latest" />
        </el-form-item>
        <el-form-item label="镜像包">
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :limit="1"
            accept=".tar,.tar.gz"
            :on-change="handleFileChange"
          >
            <el-button>选择 .tar / .tar.gz 文件</el-button>
          </el-upload>
        </el-form-item>
      </el-form>
      <el-progress v-if="uploadProgress > 0" :percentage="uploadProgress" :status="uploadProgress === 100 ? 'success' : undefined" style="margin-top: 12px" />
      <template #footer>
        <el-button @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="handleUpload">上传</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getProjects } from '@/api/projects'
import { getProjectRepositories, uploadImage } from '@/api/repositories'
import EmptyState from '@/components/EmptyState.vue'

const route = useRoute()
const projectName = route.params.name as string
const host = window.location.host

const project = ref<any>(null)
const repositories = ref<any[]>([])
const loading = ref(true)
const uploadVisible = ref(false)
const uploading = ref(false)
const uploadProgress = ref(0)
const selectedFile = ref<File | null>(null)

const uploadForm = reactive({ image_name: '', tag: 'latest' })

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

function handleFileChange(file: any) {
  selectedFile.value = file.raw
}

async function handleUpload() {
  if (!selectedFile.value) {
    ElMessage.warning('请选择文件')
    return
  }

  uploading.value = true
  uploadProgress.value = 0

  const formData = new FormData()
  formData.append('file', selectedFile.value)
  formData.append('project_name', projectName)
  if (uploadForm.image_name) formData.append('image_name', uploadForm.image_name)
  formData.append('tag', uploadForm.tag || 'latest')

  try {
    await uploadImage(formData, (percent) => { uploadProgress.value = percent })
    ElMessage.success('上传成功')
    uploadVisible.value = false
    await loadData()
  } finally {
    uploading.value = false
  }
}

async function loadData() {
  loading.value = true
  try {
    // 先获取项目信息
    const projectsData: any = await getProjects({ q: projectName, page: 1, page_size: 1 })
    const found = projectsData.items?.find((p: any) => p.name === projectName)
    if (found) {
      project.value = found
      const reposData: any = await getProjectRepositories(found.id)
      repositories.value = reposData.items || []
    }
  } catch {
    // 错误已由拦截器处理
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<style lang="scss" scoped>
.code-block {
  background: #f5f7fa;
  border-radius: 6px;
  padding: 12px 16px;
  font-family: 'Courier New', monospace;
  font-size: 13px;
  color: #606266;
  line-height: 1.8;
}

.repo-link {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #409EFF;
  font-weight: 500;
  &:hover { color: #337ecc; }
}
</style>
