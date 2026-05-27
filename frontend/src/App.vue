<template>
  <el-config-provider :locale="zhCn">
    <div class="app-container">
      <AppHeader v-if="isLoggedIn" />
      <main class="main-content">
        <router-view />
      </main>
    </div>
  </el-config-provider>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElConfigProvider } from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import { useUserStore } from '@/store/user'
import AppHeader from '@/components/AppHeader.vue'

const userStore = useUserStore()
const router = useRouter()

const isLoggedIn = computed(() => userStore.isLoggedIn)
</script>

<style lang="scss">
.app-container {
  min-height: 100vh;
  background: #f5f7fa;
}

.main-content {
  padding: 20px;
  min-height: calc(100vh - 60px);
}
</style>
