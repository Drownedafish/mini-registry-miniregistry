<template>
  <div class="page-container">
    <div class="page-header">
      <h2>仪表盘</h2>
    </div>

    <el-row :gutter="20" style="margin-bottom: 20px">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">{{ stats.project_count }}</div>
          <div class="stat-label">项目总数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">{{ stats.repository_count }}</div>
          <div class="stat-label">镜像仓库</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">{{ stats.tag_count }}</div>
          <div class="stat-label">Tag 总数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value">{{ formatSize(stats.disk_usage) }}</div>
          <div class="stat-label">磁盘占用</div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20">
      <el-col :span="16">
        <el-card shadow="hover">
          <template #header>
            <span style="font-weight: 600">快速开始</span>
          </template>
          <div class="quick-start">
            <h4>1. 配置 Docker 客户端（HTTP 模式需要）</h4>
            <div class="code-block">
              <code>编辑 /etc/docker/daemon.json，添加：</code>
              <pre>{{ insecureConfig }}</pre>
            </div>
            <h4>2. 登录仓库</h4>
            <div class="code-block">
              <code>{{ loginCommand }}</code>
            </div>
            <h4>3. 推送镜像</h4>
            <div class="code-block">
              <code>{{ pushCommands }}</code>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>
            <span style="font-weight: 600">快捷操作</span>
          </template>
          <div class="quick-actions">
            <el-button type="primary" @click="$router.push('/projects')" style="width: 100%; margin-bottom: 12px">
              <el-icon><FolderOpened /></el-icon> 项目管理
            </el-button>
            <el-button @click="$router.push('/labels')" style="width: 100%; margin-bottom: 12px">
              <el-icon><PriceTag /></el-icon> 标签管理
            </el-button>
            <el-button @click="$router.push('/settings')" style="width: 100%">
              <el-icon><Setting /></el-icon> 系统设置
            </el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getStats } from '@/api/system'

const stats = ref({
  project_count: 0,
  repository_count: 0,
  tag_count: 0,
  total_size: 0,
  disk_usage: 0,
})

const host = window.location.host

const insecureConfig = `{
  "insecure-registries": ["${host}"]
}`

const loginCommand = `docker login ${host} -u admin`
const pushCommands = `docker tag my-app:latest ${host}/myproject/my-app:latest
docker push ${host}/myproject/my-app:latest`

function formatSize(bytes: number): string {
  if (bytes === 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  const i = Math.floor(Math.log(bytes) / Math.log(1024))
  return (bytes / Math.pow(1024, i)).toFixed(1) + ' ' + units[i]
}

onMounted(async () => {
  try {
    const data: any = await getStats()
    stats.value = data
  } catch {
    // 错误已由拦截器处理
  }
})
</script>

<style lang="scss" scoped>
.quick-start {
  h4 {
    margin: 16px 0 8px;
    color: #303133;
    &:first-child { margin-top: 0; }
  }
}

.code-block {
  background: #f5f7fa;
  border-radius: 6px;
  padding: 12px 16px;
  font-family: 'Courier New', monospace;
  font-size: 13px;
  color: #606266;
  overflow-x: auto;

  pre {
    margin: 4px 0 0;
    white-space: pre-wrap;
  }
}
</style>
