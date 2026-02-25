<template>
  <div class="sidebar">
    <div class="logo">
      <el-icon :size="28" color="#409EFF"><Box /></el-icon>
      <span v-if="!appStore.sidebarCollapse" class="logo-text">MiniRegistry</span>
    </div>
    <el-menu
      :default-active="route.path"
      :collapse="appStore.sidebarCollapse"
      background-color="#1a2740"
      text-color="#bfcbd9"
      active-text-color="#409EFF"
      :collapse-transition="false"
      router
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
  </div>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'
import { useAppStore } from '@/stores/app'

const route = useRoute()
const appStore = useAppStore()
</script>

<style lang="scss" scoped>
.sidebar {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.logo-text {
  font-size: 18px;
  font-weight: 700;
  color: #fff;
  white-space: nowrap;
}

.el-menu {
  border-right: none;
  flex: 1;
}
</style>
