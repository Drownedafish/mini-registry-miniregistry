<template>
  <el-container class="layout-container">
    <el-aside :width="appStore.sidebarCollapse ? '64px' : '224px'" class="layout-aside">
      <Sidebar />
    </el-aside>
    <el-container>
      <el-header class="layout-header">
        <div class="header-left">
          <el-icon class="collapse-btn" @click="appStore.toggleSidebar">
            <Fold v-if="!appStore.sidebarCollapse" />
            <Expand v-else />
          </el-icon>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/dashboard' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item v-if="route.meta.title">{{ route.meta.title }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索镜像、项目..."
            prefix-icon="Search"
            clearable
            @keyup.enter="handleSearch"
            class="header-search"
          />
          <el-dropdown trigger="click">
            <span class="user-info">
              <div class="user-avatar">
                <el-icon :size="14"><User /></el-icon>
              </div>
              <span>{{ authStore.username }}</span>
              <el-icon :size="12"><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="router.push('/settings')">
                  <el-icon><Setting /></el-icon> 系统设置
                </el-dropdown-item>
                <el-dropdown-item divided @click="handleLogout">
                  <el-icon><SwitchButton /></el-icon> 退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main class="layout-main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useAppStore } from '@/stores/app'
import Sidebar from './Sidebar.vue'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const appStore = useAppStore()
const searchKeyword = ref('')

function handleSearch() {
  if (searchKeyword.value.trim()) {
    router.push({ path: '/search', query: { q: searchKeyword.value.trim() } })
  }
}

function handleLogout() {
  authStore.logout()
  router.push('/login')
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.layout-container {
  height: 100vh;
}

.layout-aside {
  background: $sidebar-bg;
  transition: width 0.25s ease;
  overflow: hidden;
}

.layout-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: $bg-card;
  border-bottom: 1px solid $border-color;
  padding: 0 $space-2xl;
  height: $header-height;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.03);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.collapse-btn {
  font-size: 18px;
  cursor: pointer;
  color: $text-regular;
  padding: 6px;
  border-radius: $radius-sm;
  transition: all 0.2s;
  &:hover { color: $primary-color; background: $border-light; }
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.header-search {
  width: 280px;

  :deep(.el-input__wrapper) {
    border-radius: $radius-sm;
    background: $bg-page;
    box-shadow: 0 0 0 1px $border-color inset;
    &:hover, &.is-focus {
      box-shadow: 0 0 0 1px $primary-color inset;
    }
  }
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  color: $text-regular;
  font-size: 14px;
  font-weight: 500;
  padding: 6px 10px;
  border-radius: $radius-sm;
  transition: all 0.2s;
  &:hover { color: $primary-color; background: $border-light; }
}

.user-avatar {
  width: 28px;
  height: 28px;
  border-radius: $radius-sm;
  background: $brand-gradient;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}

.layout-main {
  background: $bg-page;
  overflow-y: auto;
}
</style>
