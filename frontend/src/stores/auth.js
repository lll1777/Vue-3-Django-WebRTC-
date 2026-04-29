import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/services/api'

export const useAuthStore = defineStore('auth', () => {
  const accessToken = ref(localStorage.getItem('accessToken') || null)
  const refreshToken = ref(localStorage.getItem('refreshToken') || null)
  const user = ref(JSON.parse(localStorage.getItem('user') || 'null'))
  const isInitialized = ref(false)

  const isAuthenticated = computed(() => !!accessToken.value && !!user.value)
  const isTeacher = computed(() => user.value?.role === 'teacher')
  const isStudent = computed(() => user.value?.role === 'student')
  const isAdmin = computed(() => user.value?.role === 'admin')
  const userRole = computed(() => user.value?.role || '')
  const userName = computed(() => {
    if (!user.value) return ''
    const name = [user.value.first_name, user.value.last_name].filter(Boolean).join(' ')
    return name || user.value.email
  })

  const setTokens = (access, refresh) => {
    accessToken.value = access
    refreshToken.value = refresh
    localStorage.setItem('accessToken', access)
    localStorage.setItem('refreshToken', refresh)
  }

  const setUser = (userData) => {
    user.value = userData
    localStorage.setItem('user', JSON.stringify(userData))
  }

  const clearAuth = () => {
    accessToken.value = null
    refreshToken.value = null
    user.value = null
    localStorage.removeItem('accessToken')
    localStorage.removeItem('refreshToken')
    localStorage.removeItem('user')
  }

  const initialize = async () => {
    if (isInitialized.value) return
    
    if (accessToken.value) {
      try {
        const response = await api.get('/auth/profile/')
        setUser(response.data)
      } catch (error) {
        if (refreshToken.value) {
          try {
            const refreshResponse = await api.post('/auth/token/refresh/', {
              refresh: refreshToken.value
            })
            setTokens(refreshResponse.data.access, refreshToken.value)
            const profileResponse = await api.get('/auth/profile/')
            setUser(profileResponse.data)
          } catch (refreshError) {
            clearAuth()
          }
        } else {
          clearAuth()
        }
      }
    }
    
    isInitialized.value = true
  }

  const login = async (email, password) => {
    const response = await api.post('/auth/login/', { email, password })
    setTokens(response.data.access, response.data.refresh)
    setUser(response.data.user)
    return response.data
  }

  const register = async (userData) => {
    const response = await api.post('/auth/register/', userData)
    setTokens(response.data.access, response.data.refresh)
    setUser(response.data.user)
    return response.data
  }

  const logout = async () => {
    try {
      await api.post('/auth/logout/', { refresh: refreshToken.value })
    } catch (error) {
      console.error('Logout error:', error)
    }
    clearAuth()
  }

  const updateProfile = async (profileData) => {
    const response = await api.patch('/auth/profile/', profileData)
    setUser(response.data)
    return response.data
  }

  return {
    accessToken,
    refreshToken,
    user,
    isInitialized,
    isAuthenticated,
    isTeacher,
    isStudent,
    isAdmin,
    userRole,
    userName,
    setTokens,
    setUser,
    clearAuth,
    initialize,
    login,
    register,
    logout,
    updateProfile
  }
})
