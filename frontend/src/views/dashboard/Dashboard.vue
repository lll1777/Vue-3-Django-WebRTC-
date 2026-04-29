<template>
  <div class="dashboard">
    <h2 class="page-title">{{ welcomeMessage }}</h2>
    <p class="page-subtitle">今天是 {{ todayDate }}，祝您学习愉快！</p>
    
    <div class="stats-grid">
      <div class="stats-card blue" v-for="stat in statsData" :key="stat.label">
        <el-icon class="stats-icon"><component :is="stat.icon" /></el-icon>
        <div class="stats-value">{{ stat.value }}</div>
        <div class="stats-label">{{ stat.label }}</div>
      </div>
    </div>
    
    <el-row :gutter="24" class="dashboard-row">
      <el-col :span="16">
        <el-card class="section-card">
          <template #header>
            <div class="card-header">
              <span class="card-title">{{ authStore.isTeacher ? '我的课程' : '进行中的课程' }}</span>
              <el-button type="primary" text @click="viewAllCourses">
                查看全部 <el-icon><ArrowRight /></el-icon>
              </el-button>
            </div>
          </template>
          
          <div class="course-list">
            <div class="course-item" v-for="course in recentCourses" :key="course.id" @click="openCourse(course)">
              <div class="course-cover">
                <img :src="course.thumbnail || defaultCover" :alt="course.title" />
                <div class="course-status" :class="course.status">
                  {{ course.status_display }}
                </div>
              </div>
              <div class="course-info">
                <h3 class="course-title">{{ course.title }}</h3>
                <p class="course-teacher">
                  <el-icon><User /></el-icon>
                  {{ course.teacher?.full_name || course.teacher_name || '待确认' }}
                </p>
                <div class="course-progress" v-if="!authStore.isTeacher">
                  <el-progress 
                    :percentage="course.progress || 0" 
                    :stroke-width="8"
                    :color="course.progress >= 80 ? '#67c23a' : '#409eff'"
                  />
                </div>
                <div class="course-stats" v-if="authStore.isTeacher">
                  <span><el-icon><User /></el-icon> {{ course.students_count }} 人学习</span>
                  <span><el-icon><VideoCamera /></el-icon> {{ course.total_lessons }} 节课</span>
                </div>
              </div>
            </div>
            
            <el-empty v-if="recentCourses.length === 0" description="暂无课程" />
          </div>
        </el-card>
        
        <el-card class="section-card" style="margin-top: 24px;">
          <template #header>
            <div class="card-header">
              <span class="card-title">{{ authStore.isTeacher ? '待批改作业' : '待完成作业' }}</span>
            </div>
          </template>
          
          <el-table :data="assignments" style="width: 100%">
            <el-table-column prop="title" label="作业名称" />
            <el-table-column prop="due_date" label="截止日期" width="180">
              <template #default="{ row }">
                {{ formatDate(row.due_date) }}
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="120">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)">{{ row.status_display || row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="100" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" link size="small" @click="openAssignment(row)">
                  查看
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      
      <el-col :span="8">
        <el-card class="section-card">
          <template #header>
            <span class="card-title">今日日程</span>
          </template>
          
          <el-timeline>
            <el-timeline-item
              v-for="(activity, index) in todayActivities"
              :key="index"
              :icon="activity.icon"
              :color="activity.color"
              :type="activity.type"
            >
              <h4>{{ activity.title }}</h4>
              <p>{{ activity.time }}</p>
              <p v-if="activity.description" class="activity-desc">{{ activity.description }}</p>
            </el-timeline-item>
          </el-timeline>
          
          <el-empty v-if="todayActivities.length === 0" description="今日暂无安排" />
        </el-card>
        
        <el-card class="section-card" style="margin-top: 24px;">
          <template #header>
            <span class="card-title">快速操作</span>
          </template>
          
          <div class="quick-actions">
            <el-button 
              v-if="authStore.isTeacher" 
              type="primary" 
              class="quick-action-btn"
              @click="createCourse"
            >
              <el-icon><Plus /></el-icon>
              创建课程
            </el-button>
            
            <el-button 
              v-if="authStore.isTeacher" 
              type="success" 
              class="quick-action-btn"
              @click="createLiveRoom"
            >
              <el-icon><VideoCamera /></el-icon>
              开始直播
            </el-button>
            
            <el-button 
              v-if="authStore.isStudent" 
              type="primary" 
              class="quick-action-btn"
              @click="viewAllCourses"
            >
              <el-icon><Search /></el-icon>
              浏览课程
            </el-button>
            
            <el-button 
              class="quick-action-btn"
              @click="viewProfile"
            >
              <el-icon><User /></el-icon>
              个人中心
            </el-button>
          </div>
        </el-card>
        
        <el-card class="section-card" style="margin-top: 24px;">
          <template #header>
            <span class="card-title">学习进度</span>
          </template>
          
          <div class="progress-chart">
            <el-progress type="dashboard" :percentage="overallProgress" :width="120">
              <template #default="{ percentage }">
                <span class="progress-value">{{ percentage }}%</span>
                <span class="progress-label">总体进度</span>
              </template>
            </el-progress>
          </div>
          
          <div class="progress-stats">
            <div class="stat-item">
              <span class="stat-value">{{ studyHours }}</span>
              <span class="stat-label">学习时长(小时)</span>
            </div>
            <div class="stat-item">
              <span class="stat-value">{{ completedLessons }}</span>
              <span class="stat-label">完成课节</span>
            </div>
            <div class="stat-item">
              <span class="stat-value">{{ streakDays }}</span>
              <span class="stat-label">连续学习(天)</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import {
  User, VideoCamera, ArrowRight, Plus, Search,
  Document, Notebook, Clock, Message, Star
} from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const todayDate = computed(() => dayjs().format('YYYY年MM月DD日 dddd'))

const welcomeMessage = computed(() => {
  const hour = dayjs().hour()
  let greeting = '晚上好'
  if (hour < 6) greeting = '夜深了'
  else if (hour < 9) greeting = '早上好'
  else if (hour < 12) greeting = '上午好'
  else if (hour < 14) greeting = '中午好'
  else if (hour < 17) greeting = '下午好'
  
  return `${greeting}，${authStore.userName}！`
})

const statsData = computed(() => {
  if (authStore.isTeacher) {
    return [
      { label: '教授课程', value: '5', icon: 'VideoCamera' },
      { label: '学生总数', value: '128', icon: 'User' },
      { label: '待批改', value: '12', icon: 'Document' },
      { label: '本月课时', value: '45h', icon: 'Clock' }
    ]
  } else {
    return [
      { label: '进行中课程', value: '3', icon: 'VideoCamera' },
      { label: '已完成课节', value: '24', icon: 'Notebook' },
      { label: '待完成作业', value: '4', icon: 'Document' },
      { label: '学习时长', value: '32h', icon: 'Clock' }
    ]
  }
})

const defaultCover = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjEyMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMjAwIiBoZWlnaHQ9IjEyMCIgZmlsbD0iIzQwOWVmZiIvPjx0ZXh0IHg9IjEwMCIgeT0iNzAiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxNCIgZmlsbD0id2hpdGUiIHRleHQtYW5jaG9yPSJtaWRkbGUiPueZu+W7u+aYjiBjb3Vyc2U8L3RleHQ+PC9zdmc+'

const recentCourses = ref([])
const assignments = ref([])
const todayActivities = ref([])
const overallProgress = ref(65)
const studyHours = ref(32)
const completedLessons = ref(24)
const streakDays = ref(7)

const formatDate = (date) => {
  if (!date) return '-'
  return dayjs(date).format('YYYY-MM-DD HH:mm')
}

const getStatusType = (status) => {
  const statusMap = {
    'published': 'success',
    'draft': 'info',
    'submitted': 'warning',
    'graded': 'success',
    'late': 'danger'
  }
  return statusMap[status] || 'info'
}

const viewAllCourses = () => {
  router.push('/courses')
}

const openCourse = (course) => {
  router.push(`/courses/${course.id}`)
}

const openAssignment = (assignment) => {
  router.push(`/assignments/${assignment.id}`)
}

const createCourse = () => {
  router.push('/courses/create')
}

const createLiveRoom = () => {
  
}

const viewProfile = () => {
  router.push('/profile')
}

onMounted(() => {
  recentCourses.value = [
    {
      id: '1',
      title: 'Vue 3 高级开发实战',
      teacher_name: '张老师',
      thumbnail: '',
      status: 'published',
      status_display: '已发布',
      students_count: 45,
      total_lessons: 24,
      progress: 75
    },
    {
      id: '2',
      title: 'Django 后端开发入门到精通',
      teacher_name: '李老师',
      thumbnail: '',
      status: 'published',
      status_display: '已发布',
      students_count: 32,
      total_lessons: 36,
      progress: 45
    },
    {
      id: '3',
      title: 'WebRTC 实时通信技术',
      teacher_name: '王老师',
      thumbnail: '',
      status: 'draft',
      status_display: '草稿',
      students_count: 18,
      total_lessons: 12,
      progress: 20
    }
  ]
  
  assignments.value = [
    {
      id: '1',
      title: 'Vue 组件开发作业',
      due_date: dayjs().add(2, 'day').toISOString(),
      status: 'published',
      status_display: '已发布'
    },
    {
      id: '2',
      title: 'Django REST API 练习',
      due_date: dayjs().add(5, 'day').toISOString(),
      status: 'published',
      status_display: '已发布'
    }
  ]
  
  todayActivities.value = [
    {
      title: 'Vue 3 直播课',
      time: '14:00 - 15:30',
      description: '响应式原理深入理解',
      icon: 'VideoCamera',
      color: '#409eff',
      type: 'primary'
    },
    {
      title: '作业提交截止',
      time: '23:59',
      description: '组件开发作业',
      icon: 'Clock',
      color: '#f56c6c',
      type: 'danger'
    }
  ]
})
</script>

<style scoped>
.dashboard {
  padding: 0;
}

.page-title {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.page-subtitle {
  font-size: 14px;
  color: #909399;
  margin-bottom: 24px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
  margin-bottom: 24px;
}

.stats-card {
  padding: 24px;
  border-radius: 12px;
  color: #fff;
  position: relative;
  overflow: hidden;
}

.stats-icon {
  font-size: 48px;
  opacity: 0.8;
  margin-bottom: 12px;
}

.stats-value {
  font-size: 32px;
  font-weight: bold;
  margin-bottom: 4px;
}

.stats-label {
  font-size: 14px;
  opacity: 0.9;
}

.section-card {
  border-radius: 8px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-weight: 600;
  font-size: 16px;
}

.course-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.course-item {
  display: flex;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.course-item:hover {
  background: #ecf5ff;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.course-cover {
  width: 120px;
  height: 80px;
  border-radius: 6px;
  overflow: hidden;
  position: relative;
  flex-shrink: 0;
}

.course-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.course-status {
  position: absolute;
  top: 8px;
  right: 8px;
  padding: 2px 8px;
  font-size: 12px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
}

.course-status.published {
  background: rgba(103, 194, 58, 0.8);
}

.course-status.draft {
  background: rgba(144, 147, 153, 0.8);
}

.course-info {
  flex: 1;
  margin-left: 16px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.course-title {
  font-size: 16px;
  font-weight: 500;
  color: #303133;
  margin-bottom: 8px;
}

.course-teacher {
  font-size: 13px;
  color: #909399;
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 12px;
}

.course-stats {
  display: flex;
  gap: 16px;
  font-size: 13px;
  color: #909399;
}

.course-stats span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.quick-actions {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.quick-action-btn {
  height: 44px;
  font-size: 14px;
}

.progress-chart {
  display: flex;
  justify-content: center;
  padding: 20px 0;
}

.progress-value {
  display: block;
  font-size: 28px;
  font-weight: bold;
  color: #409eff;
  line-height: 1.2;
}

.progress-label {
  display: block;
  font-size: 12px;
  color: #909399;
}

.progress-stats {
  display: flex;
  justify-content: space-between;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

.stat-item {
  text-align: center;
}

.stat-value {
  display: block;
  font-size: 20px;
  font-weight: bold;
  color: #303133;
}

.stat-label {
  display: block;
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.activity-desc {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}
</style>
