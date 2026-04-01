<template>
  <div class="page-container">
    <div class="page-header">
      <h2>系统设置</h2>
    </div>

    <el-row :gutter="20">
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header><span style="font-weight: 600">修改密码</span></template>
          <el-form label-width="100px">
            <el-form-item label="当前密码">
              <el-input v-model="pwdForm.old_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="新密码">
              <el-input v-model="pwdForm.new_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="确认密码">
              <el-input v-model="pwdForm.confirm_password" type="password" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="changingPwd" @click="handleChangePwd">修改密码</el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>

      <el-col :span="12">
        <el-card shadow="hover" class="settings-card">
          <template #header><span class="section-title">垃圾回收</span></template>
          <p class="section-text">
            删除镜像后，实际磁盘空间不会立即释放。执行垃圾回收可清理不再引用的镜像层数据。
          </p>
          <el-button type="warning" :loading="gcRunning" @click="handleGC">
            <el-icon><Delete /></el-icon> 执行 GC
          </el-button>
          <div v-if="gcResult" class="gc-result">
            <pre>{{ gcResult }}</pre>
          </div>
        </el-card>

        <el-card shadow="hover">
          <template #header><span class="section-title">系统信息</span></template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="版本">MiniRegistry v1.0.0</el-descriptions-item>
            <el-descriptions-item label="访问地址">{{ host }}</el-descriptions-item>
            <el-descriptions-item label="TLS 证书分发命令">
              <code>{{ trustCommand }}</code>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="hover" class="log-card">
      <template #header>
        <div class="log-header">
          <span class="section-title">操作日志</span>
          <el-select v-model="logFilter" clearable placeholder="筛选操作类型" class="log-filter" @change="loadLogs">
            <el-option label="登录" value="login" />
            <el-option label="推送" value="push" />
            <el-option label="删除" value="delete" />
            <el-option label="Retag" value="retag" />
          </el-select>
        </div>
      </template>
      <el-table :data="logs" stripe>
        <el-table-column prop="username" label="用户" width="100" />
        <el-table-column prop="action" label="操作" width="100">
          <template #default="{ row }">
            <el-tag :type="actionType(row.action)" size="small">{{ row.action }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="resource_name" label="资源" min-width="200" />
        <el-table-column prop="ip_address" label="IP" width="150" />
        <el-table-column prop="created_at" label="时间" width="180" />
      </el-table>
      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="logPage"
          :page-size="20"
          :total="logTotal"
          layout="prev, pager, next"
          @current-change="loadLogs"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { changePassword } from '@/api/auth'
import { triggerGC, getLogs } from '@/api/system'

const host = window.location.host
const trustCommand = `./scripts/tls/distribute-trust.sh --registry https://${host} --nodes <node-ip1,node-ip2>`

const pwdForm = reactive({ old_password: '', new_password: '', confirm_password: '' })
const changingPwd = ref(false)
const gcRunning = ref(false)
const gcResult = ref('')
const logs = ref<any[]>([])
const logPage = ref(1)
const logTotal = ref(0)
const logFilter = ref('')

function actionType(action: string) {
  const map: Record<string, string> = {
    login: 'success', push: 'primary', delete: 'danger', retag: 'warning',
  }
  return map[action] || 'info'
}

async function handleChangePwd() {
  if (pwdForm.new_password !== pwdForm.confirm_password) {
    ElMessage.warning('两次输入的密码不一致')
    return
  }
  if (!pwdForm.new_password) {
    ElMessage.warning('请输入新密码')
    return
  }
  changingPwd.value = true
  try {
    await changePassword({ old_password: pwdForm.old_password, new_password: pwdForm.new_password })
    ElMessage.success('密码修改成功')
    pwdForm.old_password = ''
    pwdForm.new_password = ''
    pwdForm.confirm_password = ''
  } finally {
    changingPwd.value = false
  }
}

async function handleGC() {
  gcRunning.value = true
  gcResult.value = ''
  try {
    const data: any = await triggerGC()
    gcResult.value = data.output || data.message
  } finally {
    gcRunning.value = false
  }
}

async function loadLogs() {
  try {
    const params: any = { page: logPage.value, page_size: 20 }
    if (logFilter.value) params.action = logFilter.value
    const data: any = await getLogs(params)
    logs.value = data.items || []
    logTotal.value = data.total || 0
  } catch {
    // 错误已由拦截器处理
  }
}

onMounted(loadLogs)
</script>

<style scoped lang="scss">
.settings-card {
  margin-bottom: 20px;
}

.section-title {
  font-weight: 600;
}

.section-text {
  color: #606266;
  margin-bottom: 16px;
}

.gc-result {
  margin-top: 12px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 6px;
}

.gc-result pre {
  font-size: 12px;
  white-space: pre-wrap;
}

.log-card {
  margin-top: 20px;
}

.log-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.log-filter {
  width: 150px;
}

.pagination-wrap {
  text-align: center;
  margin-top: 16px;
}
</style>
