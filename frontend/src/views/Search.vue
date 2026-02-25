<template>
  <div class="page-container">
    <div class="page-header">
      <h2>全局搜索</h2>
    </div>

    <el-input
      v-model="keyword"
      placeholder="搜索镜像、项目、Tag..."
      prefix-icon="Search"
      size="large"
      clearable
      @input="debouncedSearch"
      style="margin-bottom: 24px"
    />

    <div v-loading="loading">
      <template v-if="hasResults">
        <!-- 项目结果 -->
        <div v-if="results.projects?.length" class="result-section">
          <h3>项目</h3>
          <el-table :data="results.projects" stripe>
            <el-table-column label="名称" min-width="150">
              <template #default="{ row }">
                <router-link :to="`/projects/${row.name}`">{{ row.display_name || row.name }}</router-link>
              </template>
            </el-table-column>
            <el-table-column prop="description" label="描述" min-width="200" />
            <el-table-column label="标签" width="200">
              <template #default="{ row }">
                <el-tag v-for="l in row.labels" :key="l.id" :color="l.color" effect="dark" size="small" style="margin-right: 4px">{{ l.name }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- 仓库结果 -->
        <div v-if="results.repositories?.length" class="result-section">
          <h3>镜像仓库</h3>
          <el-table :data="results.repositories" stripe>
            <el-table-column label="仓库名" min-width="250">
              <template #default="{ row }">
                <router-link :to="repoLink(row.name)">{{ row.name }}</router-link>
              </template>
            </el-table-column>
            <el-table-column prop="tag_count" label="Tags" width="100" />
          </el-table>
        </div>

        <!-- Tag 结果 -->
        <div v-if="results.tags?.length" class="result-section">
          <h3>Tags</h3>
          <el-table :data="results.tags" stripe>
            <el-table-column label="Tag 名" width="200">
              <template #default="{ row }">
                <router-link v-if="row.repo_name" :to="repoLink(row.repo_name)">{{ row.name }}</router-link>
                <span v-else>{{ row.name }}</span>
              </template>
            </el-table-column>
            <el-table-column label="Digest" min-width="300">
              <template #default="{ row }">
                <span style="font-family: monospace; font-size: 12px">{{ row.digest }}</span>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </template>

      <EmptyState v-else-if="searched && !loading" description="未找到匹配的结果" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { globalSearch } from '@/api/search'
import EmptyState from '@/components/EmptyState.vue'

const route = useRoute()
const keyword = ref((route.query.q as string) || '')
const loading = ref(false)
const searched = ref(false)
const results = ref<any>({})

let debounceTimer: any = null

const hasResults = computed(() => {
  return results.value.projects?.length || results.value.repositories?.length || results.value.tags?.length
})

function repoLink(fullName: string): string {
  // fullName 格式 "project/image"，转为 /projects/project/image
  return `/projects/${fullName}`
}

function debouncedSearch() {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => doSearch(), 300)
}

async function doSearch() {
  if (!keyword.value.trim()) {
    results.value = {}
    searched.value = false
    return
  }

  loading.value = true
  searched.value = true
  try {
    const data: any = await globalSearch({ q: keyword.value.trim() })
    results.value = data
  } catch {
    // 错误已由拦截器处理
  } finally {
    loading.value = false
  }
}

watch(() => route.query.q, (newQ) => {
  if (newQ) {
    keyword.value = newQ as string
    doSearch()
  }
})

onMounted(() => {
  if (keyword.value) doSearch()
})
</script>

<style scoped>
.result-section {
  margin-bottom: 24px;
}
.result-section h3 {
  font-size: 16px;
  color: #303133;
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid #e4e7ed;
}
</style>
