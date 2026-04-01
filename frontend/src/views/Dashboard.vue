<template>
  <div class="page-container">
    <div class="page-header">
      <div>
        <h2>仪表盘</h2>
        <p class="page-subtitle">系统运行概览</p>
      </div>
    </div>

    <el-row :gutter="20" class="stats-row">
      <el-col :span="6" v-for="(item, idx) in statItems" :key="idx">
        <el-card shadow="never" class="stat-card">
          <div class="stat-icon" :style="{ background: item.bg }">
            <el-icon :size="22" :color="item.color"><component :is="item.icon" /></el-icon>
          </div>
          <div class="stat-value">{{ item.value }}</div>
          <div class="stat-label">{{ item.label }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20">
      <el-col :span="16">
        <el-card shadow="never">
          <template #header>
            <div class="card-title">
              <el-icon :size="18" color="#3b82f6"><Promotion /></el-icon>
              <span>快速开始</span>
            </div>
          </template>
          <div class="quick-start">
            <div class="step">
              <div class="step-num">1</div>
              <div class="step-content">
                <h4>登录仓库</h4>
                <p>使用你的仓库账号执行登录命令：</p>
                <div class="code-block"><code>{{ loginCommand }}</code></div>
              </div>
            </div>
            <div class="step">
              <div class="step-num">2</div>
              <div class="step-content">
                <h4>推送镜像</h4>
                <div class="code-block"><pre>{{ pushCommands }}</pre></div>
              </div>
            </div>
            <div class="step">
              <div class="step-num">3</div>
              <div class="step-content">
                <h4>客户端信任初始化（自签 CA）</h4>
                <p>首次接入节点时，执行信任分发脚本安装 CA 证书。</p>
                <div class="code-block"><code>{{ trustCommand }}</code></div>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="never" class="quick-actions-card">
          <template #header>
            <div class="card-title">
              <el-icon :size="18" color="#6366f1"><Operation /></el-icon>
              <span>快捷操作</span>
            </div>
          </template>
          <div class="quick-actions">
            <div class="action-item" @click="$router.push('/projects')">
              <div class="action-icon action-icon-project"><el-icon><FolderOpened /></el-icon></div>
              <div>
                <div class="action-title">项目管理</div>
                <div class="action-desc">管理镜像项目</div>
              </div>
              <el-icon class="action-arrow"><ArrowRight /></el-icon>
            </div>
            <div class="action-item" @click="$router.push('/labels')">
              <div class="action-icon action-icon-label"><el-icon><PriceTag /></el-icon></div>
              <div>
                <div class="action-title">标签管理</div>
                <div class="action-desc">分类标签设置</div>
              </div>
              <el-icon class="action-arrow"><ArrowRight /></el-icon>
            </div>
            <div class="action-item" @click="$router.push('/search')">
              <div class="action-icon action-icon-search"><el-icon><Search /></el-icon></div>
              <div>
                <div class="action-title">全局搜索</div>
                <div class="action-desc">搜索镜像和项目</div>
              </div>
              <el-icon class="action-arrow"><ArrowRight /></el-icon>
            </div>
            <div class="action-item" @click="$router.push('/settings')">
              <div class="action-icon action-icon-setting"><el-icon><Setting /></el-icon></div>
              <div>
                <div class="action-title">系统设置</div>
                <div class="action-desc">密码、GC、日志</div>
              </div>
              <el-icon class="action-arrow"><ArrowRight /></el-icon>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { getStats } from '@/api/system'

const stats = ref({
  project_count: 0,
  repository_count: 0,
  tag_count: 0,
  total_size: 0,
  disk_usage: 0,
})

const host = window.location.host
const protocol = window.location.protocol
const hostWithScheme = `${protocol}//${host}`

const loginCommand = `docker login ${host} -u admin`
const pushCommands = `docker tag my-app:latest ${host}/myproject/my-app:v1.0
docker push ${host}/myproject/my-app:v1.0`
const trustCommand = `./scripts/tls/distribute-trust.sh --registry ${hostWithScheme} --nodes 10.0.0.11,10.0.0.12`

function formatSize(bytes: number): string {
  if (bytes === 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  const i = Math.floor(Math.log(bytes) / Math.log(1024))
  return (bytes / Math.pow(1024, i)).toFixed(1) + ' ' + units[i]
}

const statItems = computed(() => [
  { icon: 'FolderOpened', label: '项目总数', value: stats.value.project_count, bg: '#eff6ff', color: '#3b82f6' },
  { icon: 'Box', label: '镜像仓库', value: stats.value.repository_count, bg: '#f0fdf4', color: '#10b981' },
  { icon: 'PriceTag', label: 'Tag 总数', value: stats.value.tag_count, bg: '#fef3c7', color: '#f59e0b' },
  { icon: 'Coin', label: '磁盘占用', value: formatSize(stats.value.disk_usage), bg: '#fef2f2', color: '#ef4444' },
])

onMounted(async () => {
  try {
    const data: any = await getStats()
    stats.value = data
  } catch { /* handled */ }
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.stats-row {
  margin-bottom: 28px;
}

.quick-actions-card {
  margin-bottom: 20px;
}

.quick-start {
  .step {
    display: flex;
    gap: 16px;
    margin-bottom: 24px;
    &:last-child { margin-bottom: 0; }
  }

  .step-num {
    width: 28px;
    height: 28px;
    border-radius: 50%;
    background: $primary-color;
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 13px;
    font-weight: 700;
    flex-shrink: 0;
    margin-top: 2px;
  }

  .step-content {
    flex: 1;
    min-width: 0;

    h4 {
      font-size: 14px;
      font-weight: 600;
      color: #0f172a;
      margin-bottom: 6px;
    }

    p {
      font-size: 13px;
      color: #64748b;
      margin-bottom: 8px;

      code {
        background: #f1f5f9;
        padding: 2px 6px;
        border-radius: 4px;
        font-size: 12px;
        color: #475569;
      }
    }
  }
}

.quick-actions {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.action-icon-project {
  background: $primary-light;
  color: $primary-color;
}

.action-icon-label {
  background: #fef3c7;
  color: #f59e0b;
}

.action-icon-search {
  background: #f0fdf4;
  color: #10b981;
}

.action-icon-setting {
  background: $border-light;
  color: #64748b;
}

.action-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.2s;

  &:hover {
    background: #f8fafc;
    .action-arrow { color: #3b82f6; }
  }
}

.action-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
}

.action-title {
  font-size: 14px;
  font-weight: 600;
  color: #0f172a;
}

.action-desc {
  font-size: 12px;
  color: #94a3b8;
  margin-top: 2px;
}

.action-arrow {
  margin-left: auto;
  color: #cbd5e1;
  transition: color 0.2s;
}
</style>
