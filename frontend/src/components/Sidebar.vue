<template>
  <div class="sidebar">
    <div class="logo">
      <div class="logo-icon">
        <el-icon :size="22" color="#fff"><Box /></el-icon>
      </div>
      <transition name="fade">
        <span v-if="!appStore.sidebarCollapse" class="logo-text">MiniRegistry</span>
      </transition>
    </div>
    <el-menu
      :default-active="route.path"
      :collapse="appStore.sidebarCollapse"
      background-color="transparent"
      text-color="#94a3b8"
      active-text-color="#ffffff"
      :collapse-transition="false"
      router
      class="sidebar-menu"
    >
      <el-menu-item index="/dashboard">
        <el-icon><DataAnalysis /></el-icon>
        <template #title>仪表盘</template>
      </el-menu-item>
      <el-menu-item index="/projects">
        <el-icon><FolderOpened /></el-icon>
        <template #title>项目管理</template>
      </el-menu-item>
      <el-menu-item index="/labels">
        <el-icon><PriceTag /></el-icon>
        <template #title>标签管理</template>
      </el-menu-item>
      <el-menu-item index="/search">
        <el-icon><Search /></el-icon>
        <template #title>全局搜索</template>
      </el-menu-item>
      <el-menu-item index="/settings">
        <el-icon><Setting /></el-icon>
        <template #title>系统设置</template>
      </el-menu-item>
    </el-menu>
    <div class="sidebar-footer">
      <transition name="fade">
        <span v-if="!appStore.sidebarCollapse" class="version">v1.0.0</span>
      </transition>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'
import { useAppStore } from '@/stores/app'

const route = useRoute()
const appStore = useAppStore()
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.sidebar {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: $sidebar-bg;
}

.logo {
  height: $header-height;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  flex-shrink: 0;
}

.logo-icon {
  width: 34px;
  height: 34px;
  border-radius: $radius-sm;
  background: $brand-gradient;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.logo-text {
  font-size: 17px;
  font-weight: 800;
  color: #fff;
  white-space: nowrap;
  letter-spacing: -0.3px;
}

.sidebar-menu {
  border-right: none;
  flex: 1;
  padding: 8px 0;

  :deep(.el-menu-item) {
    height: 44px;
    line-height: 44px;
    margin: 2px 8px;
    border-radius: $radius-sm;
    font-size: 14px;
    font-weight: 500;

    &:hover {
      background: rgba(255, 255, 255, 0.06) !important;
    }

    &.is-active {
      background: rgba(59, 130, 246, 0.15) !important;
      color: #60a5fa !important;

      .el-icon { color: #60a5fa; }
    }

    .el-icon {
      font-size: 18px;
    }
  }
}

.sidebar-footer {
  padding: 12px 0;
  text-align: center;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
  flex-shrink: 0;
}

.version {
  font-size: 11px;
  color: #475569;
  letter-spacing: 0.5px;
}

.fade-enter-active, .fade-leave-active {
  transition: opacity 0.2s;
}
.fade-enter-from, .fade-leave-to {
  opacity: 0;
}
</style>
