<template>
  <div class="layout-container">
    <aside class="sidebar" :class="{ collapsed: sidebarCollapsed }">
      <div class="sidebar-header">
        <el-icon class="logo"><VideoCamera /></el-icon>
        <span class="title" v-if="!sidebarCollapsed">在线教育平台</span>
      </div>
      
      <div class="sidebar-menu">
        <div
          v-for="item in menuItems"
          :key="item.path"
          class="menu-item"
          :class="{ active: isActive(item.path) }"
          @click="navigateTo(item.path)"
        >
          <el-icon class="menu-icon">
            <component :is="item.icon" />
          </el-icon>
          <span class="menu-text" v-if="!sidebarCollapsed">{{ item.label }}</span>
        </div>
      </div>
      
      <div class="sidebar-footer">
        <div class="menu-item" @click="handleLogout">
          <el-icon class="menu-icon"><SwitchButton /></el-icon>
          <span class="menu-text" v-if="!sidebarCollapsed">退出登录</span>
        </div>
      </div>
    </aside>
    
    <div class="main-content">
      <header class="header">
        <div class="header-left">
          <el-icon class="toggle-btn" @click="sidebarCollapsed = !sidebarCollapsed">
            <component :is="sidebarCollapsed ? 'Expand' : 'Fold'" />
          </el-icon>
          <div class="breadcrumb">
            <span class="breadcrumb-item" v-for="item in breadcrumbs" :key="item.path">
              {{ item.label }}
            </span>
          </div>
        </div>
        
        <div class="header-right">
          <el-icon class="header-icon" @click="showNotifications = true">
            <Bell />
            <span class="badge" v-if="unreadCount > 0">{{ unreadCount }}</span>
          </el-icon>
          
          <el-icon class="header-icon">
            <FullScreen />
          </el-icon>
          
          <div class="user-info" @click="showUserMenu = true">
            <div class="avatar" v-if="authStore.user?.avatar">
              <img :src="authStore.user.avatar" alt="avatar" />
            </div>
            <div class="avatar" v-else>
              {{ authStore.userName?.charAt(0)?.toUpperCase() }}
            </div>
            <span class="user-name" v-if="!sidebarCollapsed">{{ authStore.userName }}</span>
          </div>
        </div>
      </header>
      
      <main class="content">
        <router-view />
      </main>
    </div>
    
    <el-dropdown
      ref="userDropdown"
      v-model:visible="showUserMenu"
      placement="bottom-end"
      trigger="click"
    >
      <template #dropdown>
        <el-dropdown-menu>
          <el-dropdown-item @click="navigateTo('/profile')">
            <el-icon><User /></el-icon>
            个人资料
          </el-dropdown-item>
          <el-dropdown-item @click="navigateTo('/settings')">
            <el-icon><Setting /></el-icon>
            系统设置
          </el-dropdown-item>
          <el-dropdown-item divided @click="handleLogout">
            <el-icon><SwitchButton /></el-icon>
            退出登录
          </el-dropdown-item>
        </el-dropdown-menu>
      </template>
    </el-dropdown>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import {
  VideoCamera, Home, Reading, Document, Notebook,
  DataAnalysis, User, Setting, SwitchButton, Bell,
  FullScreen, Expand, Fold
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const sidebarCollapsed = ref(false)
const showUserMenu = ref(false)
const showNotifications = ref(false)
const unreadCount = ref(3)

const menuItems = computed(() => {
  const items = [
    { path: '/dashboard', label: '仪表板', icon: 'Home' },
    { path: '/courses', label: '课程管理', icon: 'Reading' },
    { path: '/assignments', label: '作业管理', icon: 'Document' },
    { path: '/exams', label: '考试管理', icon: 'Notebook' },
    { path: '/analytics', label: '数据分析', icon: 'DataAnalysis' },
  ]
  
  return items
})

const breadcrumbs = computed(() => {
  const crumbs = [{ path: '/dashboard', label: '首页' }]
  
  const currentPath = route.path
  const pathMap = {
    '/courses': '课程管理',
    '/assignments': '作业管理',
    '/exams': '考试管理',
    '/analytics': '数据分析',
    '/profile': '个人资料',
    '/settings': '系统设置',
  }
  
  if (pathMap[currentPath]) {
    crumbs.push({ path: currentPath, label: pathMap[currentPath] })
  }
  
  return crumbs
})

const isActive = (path) => {
  if (path === '/dashboard') {
    return route.path === '/dashboard'
  }
  return route.path.startsWith(path)
}

const navigateTo = (path) => {
  router.push(path)
  showUserMenu.value = false
}

const handleLogout = async () => {
  try {
    await authStore.logout()
    router.push('/login')
  } catch (error) {
    console.error('Logout error:', error)
  }
}

watch(() => route.path, () => {
  showUserMenu.value = false
})
</script>

<style scoped>
.sidebar {
  background: linear-gradient(180deg, #304156 0%, #1a252f 100%);
}

.sidebar-header {
  background: rgba(0, 0, 0, 0.1);
}

.menu-item {
  transition: all 0.3s ease;
}

.menu-item:hover {
  background: rgba(64, 158, 255, 0.2);
}

.menu-item.active {
  background: linear-gradient(90deg, #409eff 0%, #66b1ff 100%);
  color: #fff;
}

.header {
  background: linear-gradient(90deg, #fff 0%, #f8fafc 100%);
}

.avatar img {
  width: 100%;
  height: 100%;
  border-radius: 50%;
  object-fit: cover;
}

.badge {
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.7;
  }
}
</style>
