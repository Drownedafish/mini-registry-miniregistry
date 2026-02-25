<template>
  <div class="page-container">
    <div class="page-header">
      <h2>标签管理</h2>
      <el-button type="primary" @click="showDialog()">
        <el-icon><Plus /></el-icon> 创建标签
      </el-button>
    </div>

    <el-table :data="labels" stripe v-loading="loading">
      <el-table-column label="标签名称" min-width="150">
        <template #default="{ row }">
          <el-tag :color="row.color" effect="dark" size="small">{{ row.name }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="颜色" width="120">
        <template #default="{ row }">
          <div style="display: flex; align-items: center; gap: 8px">
            <div :style="{ width: '20px', height: '20px', borderRadius: '4px', background: row.color }" />
            <span style="font-family: monospace; font-size: 12px">{{ row.color }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="description" label="描述" min-width="200" />
      <el-table-column prop="project_count" label="关联项目" width="100" />
      <el-table-column label="操作" width="160">
        <template #default="{ row }">
          <el-button text size="small" type="primary" @click="showDialog(row)">编辑</el-button>
          <el-popconfirm :title="`确定删除标签「${row.name}」？`" @confirm="handleDelete(row.id)">
            <template #reference>
              <el-button text size="small" type="danger">删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

    <EmptyState v-if="!loading && !labels.length" description="暂无标签">
      <el-button type="primary" @click="showDialog()">创建标签</el-button>
    </EmptyState>

    <el-dialog v-model="dialogVisible" :title="editLabel ? '编辑标签' : '创建标签'" width="450px">
      <el-form label-width="80px">
        <el-form-item label="名称">
          <el-input v-model="form.name" placeholder="标签名称" />
        </el-form-item>
        <el-form-item label="颜色">
          <el-color-picker v-model="form.color" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" placeholder="可选" />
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
import { getLabels, createLabel, updateLabel, deleteLabel } from '@/api/labels'
import EmptyState from '@/components/EmptyState.vue'

const labels = ref<any[]>([])
const loading = ref(true)
const dialogVisible = ref(false)
const editLabel = ref<any>(null)
const saving = ref(false)

const form = reactive({ name: '', color: '#409EFF', description: '' })

function showDialog(l?: any) {
  editLabel.value = l || null
  form.name = l?.name || ''
  form.color = l?.color || '#409EFF'
  form.description = l?.description || ''
  dialogVisible.value = true
}

async function handleSave() {
  if (!form.name) {
    ElMessage.warning('请输入标签名称')
    return
  }
  saving.value = true
  try {
    if (editLabel.value) {
      await updateLabel(editLabel.value.id, form)
      ElMessage.success('标签更新成功')
    } else {
      await createLabel(form)
      ElMessage.success('标签创建成功')
    }
    dialogVisible.value = false
    await loadLabels()
  } finally {
    saving.value = false
  }
}

async function handleDelete(id: number) {
  await deleteLabel(id)
  ElMessage.success('标签已删除')
  await loadLabels()
}

async function loadLabels() {
  loading.value = true
  try {
    const data: any = await getLabels()
    labels.value = data || []
  } catch {
    // 错误已由拦截器处理
  } finally {
    loading.value = false
  }
}

onMounted(loadLabels)
</script>
