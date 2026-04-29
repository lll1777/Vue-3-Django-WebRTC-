import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes = [
  {
    path: '/',
    redirect: '/dashboard'
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/Login.vue'),
    meta: { guest: true }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/auth/Register.vue'),
    meta: { guest: true }
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('@/views/dashboard/Dashboard.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/courses',
    name: 'Courses',
    component: () => import('@/views/courses/CourseList.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/courses/:id',
    name: 'CourseDetail',
    component: () => import('@/views/courses/CourseDetail.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/courses/create',
    name: 'CourseCreate',
    component: () => import('@/views/courses/CourseForm.vue'),
    meta: { requiresAuth: true, requiresTeacher: true }
  },
  {
    path: '/courses/:id/edit',
    name: 'CourseEdit',
    component: () => import('@/views/courses/CourseForm.vue'),
    meta: { requiresAuth: true, requiresTeacher: true }
  },
  {
    path: '/classroom/:roomId',
    name: 'Classroom',
    component: () => import('@/views/classroom/Classroom.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/assignments',
    name: 'Assignments',
    component: () => import('@/views/assignments/AssignmentList.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/assignments/:id',
    name: 'AssignmentDetail',
    component: () => import('@/views/assignments/AssignmentDetail.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/assignments/create',
    name: 'AssignmentCreate',
    component: () => import('@/views/assignments/AssignmentForm.vue'),
    meta: { requiresAuth: true, requiresTeacher: true }
  },
  {
    path: '/exams',
    name: 'Exams',
    component: () => import('@/views/exams/ExamList.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/exams/:id',
    name: 'ExamDetail',
    component: () => import('@/views/exams/ExamDetail.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/exams/:id/take',
    name: 'TakeExam',
    component: () => import('@/views/exams/TakeExam.vue'),
    meta: { requiresAuth: true, requiresStudent: true }
  },
  {
    path: '/exams/create',
    name: 'ExamCreate',
    component: () => import('@/views/exams/ExamForm.vue'),
    meta: { requiresAuth: true, requiresTeacher: true }
  },
  {
    path: '/analytics',
    name: 'Analytics',
    component: () => import('@/views/analytics/Analytics.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/profile',
    name: 'Profile',
    component: () => import('@/views/profile/Profile.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('@/views/settings/Settings.vue'),
    meta: { requiresAuth: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach(async (to, from, next) => {
  const authStore = useAuthStore()
  
  if (!authStore.isInitialized) {
    await authStore.initialize()
  }
  
  if (to.meta.guest && authStore.isAuthenticated) {
    next('/dashboard')
    return
  }
  
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    next('/login')
    return
  }
  
  if (to.meta.requiresTeacher && !authStore.isTeacher) {
    next('/dashboard')
    return
  }
  
  if (to.meta.requiresStudent && !authStore.isStudent) {
    next('/dashboard')
    return
  }
  
  next()
})

export default router
