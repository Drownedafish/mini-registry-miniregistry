<template>
  <div class="login-page">
    <div class="login-bg">
      <div class="bg-shape shape-1"></div>
      <div class="bg-shape shape-2"></div>
      <div class="bg-shape shape-3"></div>
    </div>
    <div class="login-card">
      <div class="login-header">
        <div class="brand-icon">
          <el-icon :size="28" color="#fff"><Box /></el-icon>
        </div>
        <h1>MiniRegistry</h1>
        <p>轻量级 Docker 镜像仓库管理系统</p>
      </div>
      <el-form ref="formRef" :model="form" :rules="rules" @submit.prevent="handleLogin">
        <el-form-item prop="username">
          <el-input
            v-model="form.username"
            prefix-icon="User"
            placeholder="用户名"
            size="large"
          />
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            v-model="form.password"
            prefix-icon="Lock"
            type="password"
            placeholder="密码"
            size="large"
            show-password
            @keyup.enter="handleLogin"
          />
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="submit-btn"
            @click="handleLogin"
          >
            登 录
          </el-button>
        </el-form-item>
      </el-form>
      <div class="login-footer">
        <span>Private Docker Registry</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import type { FormInstance } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { login } from '@/api/auth'

const router = useRouter()
const authStore = useAuthStore()
const formRef = ref<FormInstance>()
const loading = ref(false)

const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function handleLogin() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    const data: any = await login(form)
    authStore.setAuth(data.access_token, data.username)
    ElMessage.success('登录成功')
    router.push('/dashboard')
  } catch { /* handled */ } finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables' as *;

.login-page {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: $primary-dark;
  position: relative;
  overflow: hidden;
}

.login-bg {
  position: absolute;
  inset: 0;
  .bg-shape {
    position: absolute;
    border-radius: 50%;
    filter: blur(80px);
    opacity: 0.4;
  }
  .shape-1 {
    width: 500px; height: 500px;
    background: $primary-color;
    top: -15%; left: -10%;
    animation: float1 20s ease-in-out infinite;
  }
  .shape-2 {
    width: 400px; height: 400px;
    background: $info-color;
    bottom: -10%; right: -5%;
    animation: float2 25s ease-in-out infinite;
  }
  .shape-3 {
    width: 300px; height: 300px;
    background: #8b5cf6;
    top: 40%; left: 50%;
    animation: float3 18s ease-in-out infinite;
  }
}

@keyframes float1 { 0%, 100% { transform: translate(0, 0) } 50% { transform: translate(60px, 40px) } }
@keyframes float2 { 0%, 100% { transform: translate(0, 0) } 50% { transform: translate(-40px, -50px) } }
@keyframes float3 { 0%, 100% { transform: translate(0, 0) } 50% { transform: translate(30px, -30px) } }

.login-card {
  width: 400px;
  padding: 40px 36px $space-3xl;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(20px);
  border-radius: 20px;
  box-shadow: 0 25px 50px rgba(0, 0, 0, 0.25);
  position: relative;
  z-index: 1;
}

.login-header {
  text-align: center;
  margin-bottom: 32px;

  .brand-icon {
    width: 56px;
    height: 56px;
    border-radius: 16px;
    background: $brand-gradient;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 16px;
    box-shadow: 0 8px 24px rgba(59, 130, 246, 0.35);
  }

  h1 {
    font-size: 26px;
    color: #0f172a;
    font-weight: 800;
    letter-spacing: -0.5px;
  }

  p {
    color: #94a3b8;
    font-size: 13px;
    margin-top: 6px;
  }
}

.login-footer {
  text-align: center;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid #f1f5f9;

  span {
    font-size: 11px;
    color: #cbd5e1;
    letter-spacing: 1px;
    text-transform: uppercase;
  }
}

:deep(.el-input__wrapper) {
  border-radius: 10px;
  padding: 4px 12px;
}

.submit-btn {
  width: 100%;
  height: 44px;
  font-size: 15px;
  font-weight: 600;
}
</style>
