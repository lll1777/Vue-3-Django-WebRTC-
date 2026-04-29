import axios from 'axios'
import { useAuthStore } from '@/stores/auth'
import router from '@/router'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

api.interceptors.request.use(
  (config) => {
    const authStore = useAuthStore()
    if (authStore.accessToken) {
      config.headers.Authorization = `Bearer ${authStore.accessToken}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true
      const authStore = useAuthStore()
      
      try {
        const response = await api.post('/auth/token/refresh/', {
          refresh: authStore.refreshToken
        })
        
        authStore.setTokens(response.data.access, authStore.refreshToken)
        originalRequest.headers.Authorization = `Bearer ${response.data.access}`
        
        return api(originalRequest)
      } catch (refreshError) {
        authStore.clearAuth()
        router.push('/login')
        return Promise.reject(refreshError)
      }
    }
    
    return Promise.reject(error)
  }
)

export default api

export const authApi = {
  login: (email, password) => api.post('/auth/login/', { email, password }),
  register: (userData) => api.post('/auth/register/', userData),
  logout: (refresh) => api.post('/auth/logout/', { refresh }),
  getProfile: () => api.get('/auth/profile/'),
  updateProfile: (data) => api.patch('/auth/profile/', data)
}

export const courseApi = {
  getList: (params) => api.get('/courses/', { params }),
  getDetail: (id) => api.get(`/courses/${id}/`),
  create: (data) => api.post('/courses/', data),
  update: (id, data) => api.patch(`/courses/${id}/`, data),
  delete: (id) => api.delete(`/courses/${id}/`),
  enroll: (id) => api.post(`/courses/${id}/enroll/`),
  myCourses: () => api.get('/courses/my_courses/')
}

export const lessonApi = {
  getList: (courseId, params) => api.get(`/courses/${courseId}/lessons/`, { params }),
  getDetail: (courseId, lessonId) => api.get(`/courses/${courseId}/lessons/${lessonId}/`),
  create: (courseId, data) => api.post(`/courses/${courseId}/lessons/`, data),
  update: (courseId, lessonId, data) => api.patch(`/courses/${courseId}/lessons/${lessonId}/`, data),
  markProgress: (courseId, lessonId, data) => api.post(`/courses/${courseId}/lessons/${lessonId}/mark_progress/`, data)
}

export const assignmentApi = {
  getList: (params) => api.get('/assignments/', { params }),
  getDetail: (id) => api.get(`/assignments/${id}/`),
  create: (data) => api.post('/assignments/', data),
  update: (id, data) => api.patch(`/assignments/${id}/`, data),
  start: (assignmentId) => api.post('/assignments/start/', { assignment: assignmentId }),
  submit: (id, data) => api.post(`/assignments/${id}/submit/`, data),
  grade: (id, data) => api.post(`/assignments/${id}/grade/`, data)
}

export const examApi = {
  getList: (params) => api.get('/exams/', { params }),
  getDetail: (id) => api.get(`/exams/${id}/`),
  create: (data) => api.post('/exams/', data),
  update: (id, data) => api.patch(`/exams/${id}/`, data),
  start: (examId) => api.post('/exams/sessions/start/', { exam: examId }),
  pause: (id) => api.post(`/exams/sessions/${id}/pause/`),
  resume: (id) => api.post(`/exams/sessions/${id}/resume/`),
  submit: (id, data) => api.post(`/exams/sessions/${id}/submit/`, data),
  grade: (id, data) => api.post(`/exams/sessions/${id}/grade/`, data),
  reportEvent: (data) => api.post('/exams/events/report/', data)
}

export const roomApi = {
  getList: (params) => api.get('/webrtc/rooms/', { params }),
  getDetail: (id) => api.get(`/webrtc/rooms/${id}/`),
  create: (data) => api.post('/webrtc/rooms/', data),
  update: (id, data) => api.patch(`/webrtc/rooms/${id}/`, data),
  join: (id) => api.post(`/webrtc/rooms/${id}/join/`),
  leave: (id) => api.post(`/webrtc/rooms/${id}/leave/`),
  start: (id) => api.post(`/webrtc/rooms/${id}/start/`),
  end: (id) => api.post(`/webrtc/rooms/${id}/end/`),
  getICEConfig: (id) => api.get(`/webrtc/rooms/${id}/ice_config/`),
  getParticipants: (id) => api.get(`/webrtc/rooms/${id}/participants/`),
  getMessages: (id) => api.get(`/webrtc/rooms/${id}/messages/`)
}

export const analyticsApi = {
  getDashboard: () => api.get('/analytics/dashboard/'),
  getActivities: (params) => api.get('/analytics/activities/', { params }),
  getDailyRecords: (params) => api.get('/analytics/daily-records/', { params }),
  getStudentAnalytics: () => api.get('/analytics/student/'),
  getTeacherAnalytics: () => api.get('/analytics/teacher/'),
  getCourseAnalytics: (courseId) => api.get(`/analytics/course/${courseId}/`),
  getLearningPaths: () => api.get('/analytics/learning-paths/'),
  getSkills: () => api.get('/analytics/skills/')
}
