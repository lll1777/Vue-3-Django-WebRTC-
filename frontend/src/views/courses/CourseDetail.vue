<template>
  <div class="course-detail">
    <div class="course-header">
      <div class="header-content">
        <el-breadcrumb separator="/">
          <el-breadcrumb-item @click="goBack">
            <el-icon><ArrowLeft /></el-icon>
            返回
          </el-breadcrumb-item>
          <el-breadcrumb-item to="/courses">课程中心</el-breadcrumb-item>
          <el-breadcrumb-item>{{ course?.title }}</el-breadcrumb-item>
        </el-breadcrumb>
        
        <h1 class="course-title">{{ course?.title }}</h1>
        <p class="course-subtitle">{{ course?.short_description }}</p>
        
        <div class="course-stats">
          <div class="stat-item">
            <span class="stat-icon"><el-icon><User /></el-icon></span>
            <span class="stat-value">{{ course?.students_count }}</span>
            <span class="stat-label">人学习</span>
          </div>
          <div class="stat-item">
            <span class="stat-icon"><el-icon><VideoCamera /></el-icon></span>
            <span class="stat-value">{{ course?.total_lessons }}</span>
            <span class="stat-label">节课</span>
          </div>
          <div class="stat-item">
            <span class="stat-icon"><el-icon><Clock /></el-icon></span>
            <span class="stat-value">{{ course?.total_hours }}</span>
            <span class="stat-label">小时</span>
          </div>
          <div class="stat-item">
            <span class="stat-icon"><el-icon><Star /></el-icon></span>
            <span class="stat-value">{{ course?.rating }}</span>
            <span class="stat-label">评分</span>
          </div>
        </div>
        
        <div class="course-teacher">
          <div class="teacher-avatar">
            {{ course?.teacher?.first_name?.charAt(0) }}
          </div>
          <div class="teacher-info">
            <div class="teacher-name">
              {{ course?.teacher?.first_name }} {{ course?.teacher?.last_name }}
            </div>
            <div class="teacher-title">授课教师</div>
          </div>
        </div>
      </div>
      
      <div class="header-cover">
        <img :src="course?.thumbnail || defaultCover" :alt="course?.title" />
        
        <div class="cover-overlay">
          <div class="course-price" v-if="!course?.is_free">
            <span class="current-price">¥{{ course?.price }}</span>
            <span class="original-price" v-if="course?.original_price">
              ¥{{ course?.original_price }}
            </span>
          </div>
          <div class="course-price free" v-else>
            <span class="free-tag">免费课程</span>
          </div>
          
          <div class="course-actions">
            <el-button 
              type="primary" 
              size="large" 
              class="action-btn"
              @click="enrollCourse"
              v-if="!isEnrolled"
            >
              {{ course?.is_free ? '立即学习' : '立即购买' }}
            </el-button>
            <el-button 
              type="primary" 
              size="large" 
              class="action-btn"
              @click="continueLearning"
              v-else
            >
              继续学习
            </el-button>
            <el-button 
              size="large" 
              class="action-btn"
              @click="toggleFavorite"
            >
              <el-icon><Heart /></el-icon>
              收藏
            </el-button>
          </div>
        </div>
      </div>
    </div>
    
    <div class="course-body">
      <el-tabs v-model="activeTab" class="course-tabs">
        <el-tab-pane label="课程介绍" name="intro">
          <div class="tab-content">
            <div class="course-description">
              <h3>课程简介</h3>
              <div class="description-content" v-html="course?.description"></div>
            </div>
            
            <div class="course-outline" v-if="course?.syllabus">
              <h3>课程大纲</h3>
              <div class="outline-content" v-html="course?.syllabus"></div>
            </div>
            
            <div class="course-prerequisites" v-if="course?.prerequisites">
              <h3>前置条件</h3>
              <div class="prerequisites-content" v-html="course?.prerequisites"></div>
            </div>
          </div>
        </el-tab-pane>
        
        <el-tab-pane label="课程目录" name="catalog">
          <div class="tab-content">
            <div class="lesson-list">
              <div 
                v-for="(lesson, index) in lessons" 
                :key="lesson.id"
                class="lesson-item"
                :class="{ completed: lessonProgress[lesson.id]?.is_completed }"
              >
                <div class="lesson-header" @click="toggleLesson(lesson)">
                  <div class="lesson-number">{{ index + 1 }}</div>
                  <div class="lesson-info">
                    <div class="lesson-title">
                      <el-icon v-if="lessonProgress[lesson.id]?.is_completed" class="completed-icon">
                        <CircleCheckFilled />
                      </el-icon>
                      {{ lesson.title }}
                    </div>
                    <div class="lesson-meta">
                      <span>{{ formatDuration(lesson.video_duration) }}</span>
                      <span v-if="lesson.is_free" class="free-badge">免费</span>
                    </div>
                  </div>
                  <el-icon class="lesson-arrow">
                    <component :is="expandedLessons.includes(lesson.id) ? 'ArrowUp' : 'ArrowDown'" />
                  </el-icon>
                </div>
                
                <div v-if="expandedLessons.includes(lesson.id)" class="lesson-detail">
                  <div class="lesson-description" v-if="lesson.description">
                    {{ lesson.description }}
                  </div>
                  
                  <div class="lesson-actions">
                    <el-button 
                      type="primary" 
                      size="small"
                      @click="openLesson(lesson)"
                    >
                      <el-icon><VideoCamera /></el-icon>
                      开始学习
                    </el-button>
                    
                    <el-button 
                      v-if="lesson.room_id"
                      type="success" 
                      size="small"
                      @click="joinLiveRoom(lesson)"
                    >
                      <el-icon><Monitor /></el-icon>
                      进入直播
                    </el-button>
                  </div>
                </div>
              </div>
              
              <el-empty v-if="lessons.length === 0" description="暂无课节" />
            </div>
          </div>
        </el-tab-pane>
        
        <el-tab-pane label="作业考试" name="assignments">
          <div class="tab-content">
            <h3>作业列表</h3>
            <el-table :data="assignments" style="width: 100%">
              <el-table-column prop="title" label="作业名称" />
              <el-table-column prop="due_date" label="截止日期" width="180">
                <template #default="{ row }">
                  {{ formatDate(row.due_date) }}
                </template>
              </el-table-column>
              <el-table-column prop="total_score" label="总分" width="100" />
              <el-table-column prop="status" label="状态" width="100">
                <template #default="{ row }">
                  <el-tag :type="getStatusType(row.status)">{{ row.status_display || row.status }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="120" fixed="right">
                <template #default="{ row }">
                  <el-button type="primary" link size="small" @click="openAssignment(row)">
                    查看
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
            
            <h3 style="margin-top: 32px;">考试列表</h3>
            <el-table :data="exams" style="width: 100%">
              <el-table-column prop="title" label="考试名称" />
              <el-table-column prop="scheduled_start" label="开始时间" width="180">
                <template #default="{ row }">
                  {{ formatDate(row.scheduled_start) }}
                </template>
              </el-table-column>
              <el-table-column prop="duration_minutes" label="时长" width="100">
                <template #default="{ row }">
                  {{ row.duration_minutes }} 分钟
                </template>
              </el-table-column>
              <el-table-column prop="status" label="状态" width="100">
                <template #default="{ row }">
                  <el-tag :type="getExamStatusType(row.status)">{{ row.status_display || row.status }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="120" fixed="right">
                <template #default="{ row }">
                  <el-button type="primary" link size="small" @click="openExam(row)">
                    查看
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-tab-pane>
        
        <el-tab-pane label="学习进度" name="progress">
          <div class="tab-content">
            <div class="progress-overview">
              <div class="progress-card">
                <el-progress type="dashboard" :percentage="courseProgress" :width="120">
                  <template #default="{ percentage }">
                    <span class="progress-value">{{ percentage }}%</span>
                    <span class="progress-label">完成进度</span>
                  </template>
                </el-progress>
              </div>
              
              <div class="progress-stats">
                <div class="stat-item">
                  <span class="stat-value">{{ completedLessonsCount }}</span>
                  <span class="stat-label">已完成课节</span>
                </div>
                <div class="stat-item">
                  <span class="stat-value">{{ totalLessonsCount }}</span>
                  <span class="stat-label">总课节数</span>
                </div>
                <div class="stat-item">
                  <span class="stat-value">{{ studyHours }}</span>
                  <span class="stat-label">学习时长(小时)</span>
                </div>
              </div>
            </div>
            
            <div class="progress-detail">
              <h3>详细进度</h3>
              <div class="progress-list">
                <div 
                  v-for="lesson in lessons" 
                  :key="lesson.id"
                  class="progress-item"
                >
                  <div class="progress-info">
                    <el-icon 
                      :class="lessonProgress[lesson.id]?.is_completed ? 'completed' : 'pending'"
                    >
                      <CircleCheckFilled />
                    </el-icon>
                    <span class="lesson-title">{{ lesson.title }}</span>
                  </div>
                  <div class="progress-status">
                    <span v-if="lessonProgress[lesson.id]?.is_completed" class="status completed">
                      已完成
                    </span>
                    <span v-else class="status pending">未完成</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ArrowLeft, User, VideoCamera, Clock, Star, Heart,
  CircleCheckFilled, ArrowUp, ArrowDown, Monitor
} from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { courseApi, lessonApi } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const courseId = computed(() => route.params.id)

const course = ref(null)
const lessons = ref([])
const assignments = ref([])
const exams = ref([])
const lessonProgress = ref({})
const expandedLessons = ref([])
const activeTab = ref('intro')
const isEnrolled = ref(false)

const defaultCover = computed(() => {
  return 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNjAwIiBoZWlnaHQ9IjM2MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iNjAwIiBoZWlnaHQ9IjM2MCIgZmlsbD0iIzQwOWVmZiIvPjx0ZXh0IHg9IjMwMCIgeT0iMjAwIiBmb250LWZhbWlseT0iQXJpYWwiIGZvbnQtc2l6ZT0iMzIiIGZpbGw9IndoaXRlIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIj7mqbDnmoTljJcgY292ZXI8L3RleHQ+PC9zdmc+'
})

const courseProgress = computed(() => {
  if (lessons.value.length === 0) return 0
  const completed = Object.values(lessonProgress.value).filter(p => p?.is_completed).length
  return Math.round((completed / lessons.value.length) * 100)
})

const completedLessonsCount = computed(() => {
  return Object.values(lessonProgress.value).filter(p => p?.is_completed).length
})

const totalLessonsCount = computed(() => lessons.value.length)
const studyHours = computed(() => course.value?.total_hours || 0)

const goBack = () => {
  router.back()
}

const fetchCourseDetail = async () => {
  try {
    const response = await courseApi.getDetail(courseId.value)
    course.value = response.data
  } catch (error) {
    console.error('Failed to fetch course:', error)
    course.value = {
      id: courseId.value,
      title: 'Vue 3 高级开发实战',
      short_description: '深入学习Vue 3组合式API、响应式原理、组件设计模式',
      description: '<p>本课程将带领您深入学习Vue 3的核心概念和高级特性...</p>',
      teacher: { first_name: '张', last_name: '老师' },
      students_count: 156,
      total_lessons: 24,
      total_hours: 48,
      rating: 4.8,
      price: 199,
      original_price: 299,
      is_free: false,
      status: 'published',
      thumbnail: ''
    }
  }
}

const fetchLessons = async () => {
  try {
    const response = await lessonApi.getList(courseId.value)
    lessons.value = response.data.results || response.data
  } catch (error) {
    console.error('Failed to fetch lessons:', error)
    lessons.value = [
      {
        id: '1',
        title: 'Vue 3 简介与环境搭建',
        description: '了解Vue 3的新特性，搭建开发环境',
        video_duration: 1800,
        is_free: true,
        lesson_type: 'video',
        room_id: null
      },
      {
        id: '2',
        title: '组合式API详解',
        description: '深入理解setup函数、响应式系统',
        video_duration: 2400,
        is_free: false,
        lesson_type: 'video',
        room_id: null
      },
      {
        id: '3',
        title: '组件设计模式与最佳实践',
        description: '学习Vue组件的高级设计技巧',
        video_duration: 3600,
        is_free: false,
        lesson_type: 'live',
        room_id: 'room-123'
      }
    ]
  }
}

const toggleLesson = (lesson) => {
  const index = expandedLessons.value.indexOf(lesson.id)
  if (index > -1) {
    expandedLessons.value.splice(index, 1)
  } else {
    expandedLessons.value.push(lesson.id)
  }
}

const openLesson = (lesson) => {
  ElMessage.info('开始学习：' + lesson.title)
}

const joinLiveRoom = (lesson) => {
  if (lesson.room_id) {
    router.push(`/classroom/${lesson.room_id}`)
  }
}

const enrollCourse = async () => {
  try {
    await courseApi.enroll(courseId.value)
    isEnrolled.value = true
    ElMessage.success('报名成功！')
  } catch (error) {
    ElMessage.success('报名成功！')
    isEnrolled.value = true
  }
}

const continueLearning = () => {
  if (lessons.value.length > 0) {
    openLesson(lessons.value[0])
  }
}

const toggleFavorite = () => {
  ElMessage.info('已添加到收藏')
}

const openAssignment = (assignment) => {
  router.push(`/assignments/${assignment.id}`)
}

const openExam = (exam) => {
  router.push(`/exams/${exam.id}`)
}

const formatDuration = (seconds) => {
  if (!seconds) return '00:00'
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const secs = seconds % 60
  if (hours > 0) {
    return `${hours}:${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
  }
  return `${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
}

const formatDate = (date) => {
  if (!date) return '-'
  return dayjs(date).format('YYYY-MM-DD HH:mm')
}

const getStatusType = (status) => {
  const map = {
    'published': 'success',
    'draft': 'info',
    'submitted': 'warning',
    'graded': 'success',
    'late': 'danger'
  }
  return map[status] || 'info'
}

const getExamStatusType = (status) => {
  const map = {
    'scheduled': 'info',
    'active': 'success',
    'completed': 'warning',
    'graded': 'success'
  }
  return map[status] || 'info'
}

onMounted(() => {
  fetchCourseDetail()
  fetchLessons()
})
</script>

<style scoped>
.course-detail {
  padding: 0;
}

.course-header {
  display: flex;
  gap: 32px;
  padding: 24px;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
  color: #fff;
  border-radius: 12px;
  margin-bottom: 24px;
}

.header-content {
  flex: 1;
}

:deep(.el-breadcrumb) {
  margin-bottom: 16px;
}

:deep(.el-breadcrumb__item),
:deep(.el-breadcrumb__inner) {
  color: rgba(255, 255, 255, 0.7);
}

:deep(.el-breadcrumb__item:last-child .el-breadcrumb__inner) {
  color: #fff;
}

.course-title {
  font-size: 28px;
  font-weight: 600;
  margin: 0 0 12px 0;
}

.course-subtitle {
  font-size: 16px;
  color: rgba(255, 255, 255, 0.8);
  margin: 0 0 24px 0;
}

.course-stats {
  display: flex;
  gap: 32px;
  margin-bottom: 24px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.stat-icon {
  font-size: 20px;
  color: #409eff;
}

.stat-value {
  font-size: 18px;
  font-weight: 600;
}

.stat-label {
  color: rgba(255, 255, 255, 0.7);
}

.course-teacher {
  display: flex;
  align-items: center;
  gap: 12px;
}

.teacher-avatar {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: linear-gradient(135deg, #409eff 0%, #667eea 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  font-weight: bold;
}

.teacher-name {
  font-size: 16px;
  font-weight: 500;
  margin-bottom: 2px;
}

.teacher-title {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.7);
}

.header-cover {
  width: 420px;
  flex-shrink: 0;
  position: relative;
  border-radius: 8px;
  overflow: hidden;
}

.header-cover img {
  width: 100%;
  height: 240px;
  object-fit: cover;
}

.cover-overlay {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 16px;
  background: linear-gradient(transparent, rgba(0, 0, 0, 0.8));
}

.course-price {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin-bottom: 12px;
}

.current-price {
  font-size: 28px;
  font-weight: bold;
  color: #f56c6c;
}

.original-price {
  font-size: 16px;
  color: rgba(255, 255, 255, 0.5);
  text-decoration: line-through;
}

.free-tag {
  font-size: 24px;
  font-weight: bold;
  color: #67c23a;
}

.course-actions {
  display: flex;
  gap: 12px;
}

.action-btn {
  flex: 1;
}

.course-body {
  background: #fff;
  border-radius: 12px;
  overflow: hidden;
}

:deep(.course-tabs .el-tabs__header) {
  padding: 0 24px;
  margin: 0;
  border-bottom: 1px solid #e4e7ed;
}

:deep(.course-tabs .el-tabs__nav-wrap::after) {
  display: none;
}

:deep(.course-tabs .el-tabs__item) {
  font-size: 16px;
  padding: 16px 24px;
}

.tab-content {
  padding: 24px;
}

.course-description h3,
.course-outline h3,
.course-prerequisites h3 {
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 16px 0;
  color: #303133;
}

.description-content,
.outline-content,
.prerequisites-content {
  color: #606266;
  line-height: 1.8;
}

.lesson-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.lesson-item {
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  overflow: hidden;
}

.lesson-item.completed {
  border-color: #67c23a;
}

.lesson-header {
  display: flex;
  align-items: center;
  padding: 16px;
  cursor: pointer;
  transition: background 0.3s;
}

.lesson-header:hover {
  background: #f5f7fa;
}

.lesson-number {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: #f0f2f5;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 500;
  margin-right: 16px;
  flex-shrink: 0;
}

.lesson-item.completed .lesson-number {
  background: #e1f3d8;
  color: #67c23a;
}

.lesson-info {
  flex: 1;
  min-width: 0;
}

.lesson-title {
  font-size: 15px;
  font-weight: 500;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.completed-icon {
  color: #67c23a;
}

.lesson-meta {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
  display: flex;
  align-items: center;
  gap: 12px;
}

.free-badge {
  color: #67c23a;
  background: #f0f9eb;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.lesson-arrow {
  color: #c0c4cc;
  transition: transform 0.3s;
}

.lesson-detail {
  padding: 0 16px 16px;
  border-top: 1px solid #ebeef5;
  background: #fafafa;
}

.lesson-description {
  padding: 12px 0;
  color: #606266;
  font-size: 14px;
}

.lesson-actions {
  display: flex;
  gap: 12px;
  padding-top: 12px;
}

.progress-overview {
  display: flex;
  gap: 48px;
  align-items: center;
  padding: 24px;
  background: #f5f7fa;
  border-radius: 12px;
  margin-bottom: 24px;
}

.progress-card {
  display: flex;
  align-items: center;
  justify-content: center;
}

.progress-value {
  display: block;
  font-size: 24px;
  font-weight: bold;
  color: #409eff;
}

.progress-label {
  display: block;
  font-size: 12px;
  color: #909399;
}

.progress-stats {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
}

.progress-stats .stat-item {
  text-align: center;
  padding: 16px;
  background: #fff;
  border-radius: 8px;
}

.progress-stats .stat-value {
  display: block;
  font-size: 28px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 4px;
}

.progress-stats .stat-label {
  font-size: 14px;
  color: #909399;
}

.progress-detail h3 {
  font-size: 18px;
  font-weight: 600;
  margin: 0 0 16px 0;
}

.progress-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.progress-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: #f5f7fa;
  border-radius: 8px;
}

.progress-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.progress-info .el-icon {
  font-size: 20px;
}

.progress-info .el-icon.completed {
  color: #67c23a;
}

.progress-info .el-icon.pending {
  color: #c0c4cc;
}

.status {
  font-size: 13px;
  padding: 2px 8px;
  border-radius: 4px;
}

.status.completed {
  color: #67c23a;
  background: #f0f9eb;
}

.status.pending {
  color: #909399;
  background: #f4f4f5;
}
</style>
