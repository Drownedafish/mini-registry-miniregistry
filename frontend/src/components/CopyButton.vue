<template>
  <el-tooltip :content="copied ? '已复制' : '点击复制'" placement="top">
    <el-icon class="copy-btn" @click="handleCopy">
      <DocumentCopy />
    </el-icon>
  </el-tooltip>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'

const props = defineProps<{ text: string }>()
const copied = ref(false)

function fallbackCopy(text: string): boolean {
  const ta = document.createElement('textarea')
  ta.value = text
  ta.style.position = 'fixed'
  ta.style.left = '-9999px'
  document.body.appendChild(ta)
  ta.select()
  let ok = false
  try { ok = document.execCommand('copy') } catch { ok = false }
  document.body.removeChild(ta)
  return ok
}

async function handleCopy() {
  let ok = false
  if (navigator.clipboard && window.isSecureContext) {
    try {
      await navigator.clipboard.writeText(props.text)
      ok = true
    } catch { /* fallback below */ }
  }
  if (!ok) {
    ok = fallbackCopy(props.text)
  }
  if (ok) {
    copied.value = true
    ElMessage.success('已复制到剪贴板')
    setTimeout(() => { copied.value = false }, 2000)
  } else {
    ElMessage.error('复制失败')
  }
}
</script>

<style scoped>
.copy-btn {
  cursor: pointer;
  color: #409EFF;
  font-size: 16px;
  vertical-align: middle;
}
.copy-btn:hover {
  color: #337ecc;
}
</style>
