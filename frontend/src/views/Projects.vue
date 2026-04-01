<template>
  <div class="page-container">
    <div class="page-header">
      <h2>项目管理</h2>
      <div class="header-actions">
        <el-popconfirm
          v-if="selectedProjects.length"
          :title="`确定删除选中的 ${selectedProjects.length} 个项目？所有镜像将被删除`"
          @confirm="handleBatchDelete"
        >
          <template #reference>
            <el-button type="danger" :loading="batchDeleting">
              <el-icon><Delete /></el-icon> 批量删除 ({{ selectedProjects.length }})
            </el-button>
          </template>
        </el-popconfirm>
        <el-select v-model="filterLabel" placeholder="按标签筛选" clearable class="label-filter" @change="loadProjects">
          <el-option v-for="l in labels" :key="l.id" :label="l.name" :value="l.id" />
        </el-select>
        <el-button type="primary" @click="showDialog()">
          <el-icon><Plus /></el-icon> 创建项目
        </el-button>
      </div>
    </div>

    <el-row :gutter="16" v-if="projects.length">
      <el-col :span="8" v-for="p in projects" :key="p.id" class="project-col">
        <el-card shadow="hover" class="project-card" @click="$router.push(`/projects/${p.name}`)">
          <div class="project-top-bar">
            <el-checkbox
              :model-value="selectedProjects.includes(p.id)"
              @click.stop
              @change="(val: boolean) => toggleSelect(p.id, val)"
            />
          </div>
          <div class="project-name">
            <el-icon color="#409EFF"><FolderOpened /></el-icon>
            <span>{{ p.display_name || p.name }}</span>
          </div>
          <div class="project-namespace">{{ p.name }}</div>
          <div class="project-desc">{{ p.description || '暂无描述' }}</div>
          <div class="project-meta">
            <span><el-icon><Box /></el-icon> {{ p.image_count }} 个镜像</span>
            <span>{{ formatDate(p.updated_at) }}</span>
          </div>
          <div class="project-labels" v-if="p.labels?.length">
            <el-tag
              v-for="l in p.labels"
              :key="l.id"
              :color="l.color"
              size="small"
              effect="dark"
              class="project-label"
            >{{ l.name }}</el-tag>
          </div>
          <div class="project-actions" @click.stop>
            <el-button text size="small" @click="showDialog(p)">编辑</el-button>
            <el-popconfirm title="确定要删除此项目？所有镜像将被删除" @confirm="handleDelete(p.id)">
              <template #reference>
                <el-button text size="small" type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <EmptyState v-else description="暂无项目">
      <el-button type="primary" @click="showDialog()">创建第一个项目</el-button>
    </EmptyState>

    <el-dialog v-model="dialogVisible" :title="editProject ? '编辑项目' : '创建项目'" width="500px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="项目名称" prop="name">
          <el-input v-model="form.name" placeholder="小写字母/数字/连字符" :disabled="!!editProject" />
        </el-form-item>
        <el-form-item label="显示名称">
          <el-input v-model="form.display_name" placeholder="支持中文" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="标签">
          <el-select v-model="form.label_ids" multiple placeholder="选择标签" style="width: 100%">
            <el-option v-for="l in labels" :key="l.id" :label="l.name" :value="l.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import type { FormInstance } from 'element-plus'
import { getProjects, createProject, updateProject, deleteProject, batchDeleteProjects } from '@/api/projects'
import { getLabels } from '@/api/labels'
import EmptyState from '@/components/EmptyState.vue'

const projects = ref<any[]>([])
const labels = ref<any[]>([])
const filterLabel = ref<number | undefined>()
const dialogVisible = ref(false)
const editProject = ref<any>(null)
const saving = ref(false)
const formRef = ref<FormInstance>()
const selectedProjects = ref<number[]>([])
const batchDeleting = ref(false)

const form = reactive({
  name: '',
  display_name: '',
  description: '',
  label_ids: [] as number[],
})

const rules = {
  name: [
    { required: true, message: '请输入项目名称', trigger: 'blur' },
    { pattern: /^[a-z0-9][a-z0-9-]*[a-z0-9]$|^[a-z0-9]$/, message: '仅支持小写字母/数字/连字符', trigger: 'blur' },
  ],
}

function formatDate(d: string | null) {
  if (!d) return '-'
  return new Date(d).toLocaleDateString('zh-CN')
}

function showDialog(p?: any) {
  editProject.value = p || null
  if (p) {
    form.name = p.name
    form.display_name = p.display_name || ''
    form.description = p.description || ''
    form.label_ids = p.labels?.map((l: any) => l.id) || []
  } else {
    form.name = ''
    form.display_name = ''
    form.description = ''
    form.label_ids = []
  }
  dialogVisible.value = true
}

async function handleSave() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  saving.value = true
  try {
    if (editProject.value) {
      await updateProject(editProject.value.id, {
        display_name: form.display_name,
        description: form.description,
        label_ids: form.label_ids,
      })
      ElMessage.success('项目更新成功')
    } else {
      await createProject(form)
      ElMessage.success('项目创建成功')
    }
    dialogVisible.value = false
    await loadProjects()
  } finally {
    saving.value = false
  }
}

async function handleDelete(id: number) {
  await deleteProject(id)
  ElMessage.success('项目已删除')
  selectedProjects.value = selectedProjects.value.filter(i => i !== id)
  await loadProjects()
}

function toggleSelect(id: number, checked: boolean) {
  if (checked) {
    if (!selectedProjects.value.includes(id)) selectedProjects.value.push(id)
  } else {
    selectedProjects.value = selectedProjects.value.filter(i => i !== id)
  }
}

async function handleBatchDelete() {
  batchDeleting.value = true
  try {
    const res: any = await batchDeleteProjects(selectedProjects.value)
    ElMessage.success(res.message || '删除完成')
    selectedProjects.value = []
    await loadProjects()
  } catch { /* handled */ } finally {
    batchDeleting.value = false
  }
}

async function loadProjects() {
  try {
    const params: any = { page: 1, page_size: 100 }
    if (filterLabel.value) params.label_id = filterLabel.value
    const data: any = await getProjects(params)
    projects.value = data.items || []
  } catch {
    // 错误已由拦截器处理
  }
}

async function loadLabels() {
  try {
    const data: any = await getLabels()
    labels.value = data || []
  } catch {
    // 忽略
  }
}

onMounted(() => {
  loadProjects()
  loadLabels()
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.header-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

.label-filter {
  width: 160px;
}

.project-col {
  margin-bottom: 16px;
}

.project-card {
  cursor: pointer;
  transition: transform 0.25s, box-shadow 0.25s;
  border: 1px solid #e2e8f0 !important;
  &:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 25px rgba(0, 0, 0, 0.08) !important;
  }
}

.project-label {
  margin-right: 4px;
}

.project-name {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 16px;
  font-weight: 700;
  color: #0f172a;

  .el-icon {
    width: 32px;
    height: 32px;
    border-radius: 8px;
    background: #eff6ff;
    display: flex;
    align-items: center;
    justify-content: center;
  }
}

.project-namespace {
  font-size: 12px;
  color: #94a3b8;
  margin: 4px 0 10px;
  font-family: 'SF Mono', monospace;
}

.project-desc {
  font-size: 13px;
  color: #64748b;
  margin-bottom: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.project-meta {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #94a3b8;
  margin-bottom: 10px;

  span {
    display: flex;
    align-items: center;
    gap: 4px;
  }
}

.project-labels {
  margin-bottom: 10px;
}

.project-top-bar {
  display: flex;
  justify-content: flex-end;
  margin: -4px -4px 6px 0;
}

.project-actions {
  display: flex;
  justify-content: flex-end;
  gap: 4px;
  padding-top: 10px;
  border-top: 1px solid #f1f5f9;
}
</style>
