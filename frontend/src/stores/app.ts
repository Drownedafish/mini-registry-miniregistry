import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useAppStore = defineStore('app', () => {
  const sidebarCollapse = ref(false)

  function toggleSidebar() {
    sidebarCollapse.value = !sidebarCollapse.value
  }

  return { sidebarCollapse, toggleSidebar }
})
