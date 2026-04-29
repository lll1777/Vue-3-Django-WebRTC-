<template>
  <div class="course-list">
    <div class="page-header">
      <h2 class="page-title">课程管理</h2>
      <el-button type="primary" v-if="authStore.isTeacher" @click="createCourse">
        <el-icon><Plus /></el-icon>
        创建课程
      </el-button>
    </div>
    
    <div class="search-bar">
      <el-input
        v-model="searchKeyword"
        placeholder="搜索课程名称..."
        style="width: 300px"
        clearable
        @clear="searchCourses"
        @keyup.enter="searchCourses"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
      
      <el-select
        v-model="filterCategory"
        placeholder="选择分类"
        clearable
        style="width: 180px"
        @change="filterCourses"
      >
        <el-option
          v-for="category in categories"
          :key="category.id"
          :label="category.name"
          :value="category.id"
        />
      </el-select>
      
      <el-select
        v-model="filterStatus"
        placeholder="选择状态"
        clearable
        style="width: 150px"
        @change="filterCourses"
      >
        <el-option label="已发布" value="published" />
        <el-option label="草稿" value="draft" />
        <el-option label="已归档" value="archived" />
      </el-select>
    </div>
    
    <div class="course-grid">
      <div
        v-for="course in courses"
        :key="course.id"
        class="course-card"
        @click="openCourseDetail(course)"
      >
        <div class="course-cover">
          <img
            :src="course.thumbnail || defaultCover"
            :alt="course.title"
          />
          <div class="course-badge" :class="course.course_type">
            {{ course.course_type_display }}
          </div>
        </div>
        
        <div class="course-info">
          <h3 class="course-title">{{ course.title }}</h3>
          <p class="course-desc">{{ course.short_description || course.description }}</p>
          
          <div class="course-meta">
            <span class="meta-item">
              <el-icon><User /></el-icon>
              {{ course.teacher?.first_name }} {{ course.teacher?.last_name }}
            </span>
            <span class="meta-item">
              <el-icon><VideoCamera /></el-icon>
              {{ course.total_lessons }} 节课
            </span>
            <span class="meta-item">
              <el-icon><UserFilled /></el-icon>
              {{ course.students_count }} 人学习
            </span>
          </div>
          
          <div class="course-footer">
            <div class="course-rating">
              <el-rate
                v-model="course.rating"
                disabled
                show-text
                text-color="#ff9900"
              />
            </div>
            
            <div class="course-price" v-if="!course.is_free">
              <span class="price">¥{{ course.price }}</span>
              <span class="original-price" v-if="course.original_price">
                ¥{{ course.original_price }}
              </span>
            </div>
            <div class="course-price free" v-else>
              <span class="free-tag">免费</span>
            </div>
          </div>
        </div>
        
        <div class="course-status" :class="course.status">
          {{ course.status_display }}
        </div>
      </div>
      
      <el-empty v-if="courses.length === 0" description="暂无课程" />
    </div>
    
    <div class="pagination-container" v-if="total > pageSize">
      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="total"
        :page-sizes="[12, 24, 48]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handleCurrentChange"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import {
  Plus, Search, User, VideoCamera, UserFilled
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { courseApi } from '@/services/api'

const router = useRouter()
const authStore = useAuthStore()

const searchKeyword = ref('')
const filterCategory = ref('')
const filterStatus = ref('')

const courses = ref([])
const categories = ref([])
const currentPage = ref(1)
const pageSize = ref(12)
const total = ref(0)

const defaultCover = computed(() => {
  return 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzAwIiBoZWlnaHQ9IjE4MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMzAwIiBoZWlnaHQ9IjE4MCIgZmlsbD0iIzQwOWVmZiIvPjx0ZXh0IHg9IjE1MCIgeT0iMTAwIiBmb250LWZhbWlseT0iQXJpYWwiIGZvbnQtc2l6ZT0iMTgiIGZpbGw9IndoaXRlIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIj7mqbDnmoTjgIHljJcgPC90ZXh0Pjwvc3ZnPg=='
})

const fetchCourses = async () => {
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value
    }
    
    if (searchKeyword.value) {
      params.search = searchKeyword.value
    }
    if (filterStatus.value) {
      params.status = filterStatus.value
    }
    
    const response = await courseApi.getList(params)
    courses.value = response.data.results || response.data
    total.value = response.data.count || courses.value.length
  } catch (error) {
    console.error('Failed to fetch courses:', error)
    courses.value = [
      {
        id: '1',
        title: 'Vue 3 高级开发实战',
        short_description: '深入学习Vue 3组合式API、响应式原理、组件设计模式',
        course_type: 'live',
        course_type_display: '直播课程',
        status: 'published',
        status_display: '已发布',
        teacher: { first_name: '张', last_name: '老师' },
        total_lessons: 24,
        students_count: 156,
        rating: 4.8,
        price: 199,
        original_price: 299,
        is_free: false,
        thumbnail: ''
      },
      {
        id: '2',
        title: 'Django 后端开发入门到精通',
        short_description: '从Python基础到Django REST Framework全栈开发',
        course_type: 'recorded',
        course_type_display: '录播课程',
        status: 'published',
        status_display: '已发布',
        teacher: { first_name: '李', last_name: '老师' },
        total_lessons: 36,
        students_count: 234,
        rating: 4.9,
        price: 299,
        original_price: 399,
        is_free: false,
        thumbnail: ''
      },
      {
        id: '3',
        title: 'WebRTC 实时通信技术',
        short_description: '音视频通信、信令服务、P2P连接原理与实战',
        course_type: 'hybrid',
        course_type_display: '混合课程',
        status: 'published',
        status_display: '已发布',
        teacher: { first_name: '王', last_name: '老师' },
        total_lessons: 18,
        students_count: 89,
        rating: 4.7,
        price: 0,
        original_price: null,
        is_free: true,
        thumbnail: ''
      },
      {
        id: '4',
        title: 'React 18 新特性详解',
        short_description: 'Concurrent Mode、Suspense、Server Components',
        course_type: 'recorded',
        course_type_display: '录播课程',
        status: 'draft',
        status_display: '草稿',
        teacher: { first_name: '赵', last_name: '老师' },
        total_lessons: 12,
        students_count: 0,
        rating: 5.0,
        price: 149,
        original_price: 199,
        is_free: false,
        thumbnail: ''
      }
    ]
    total.value = courses.value.length
  }
}

const searchCourses = () => {
  currentPage.value = 1
  fetchCourses()
}

const filterCourses = () => {
  currentPage.value = 1
  fetchCourses()
}

const createCourse = () => {
  router.push('/courses/create')
}

const openCourseDetail = (course) => {
  router.push(`/courses/${course.id}`)
}

const handleSizeChange = (val) => {
  pageSize.value = val
  fetchCourses()
}

const handleCurrentChange = (val) => {
  currentPage.value = val
  fetchCourses()
}

onMounted(() => {
  fetchCourses()
})
</script>

<style scoped>
.course-list {
  padding: 0;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-title {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.search-bar {
  display: flex;
  gap: 16px;
  margin-bottom: 24px;
  flex-wrap: wrap;
}

.course-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 24px;
}

.course-card {
  background: #fff;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  cursor: pointer;
  transition: all 0.3s;
  position: relative;
}

.course-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
}

.course-cover {
  position: relative;
  height: 180px;
  overflow: hidden;
}

.course-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.course-badge {
  position: absolute;
  top: 12px;
  left: 12px;
  padding: 4px 12px;
  font-size: 12px;
  border-radius: 4px;
  color: #fff;
}

.course-badge.live {
  background: linear-gradient(135deg, #f56c6c 0%, #ff7875 100%);
}

.course-badge.recorded {
  background: linear-gradient(135deg, #67c23a 0%, #95d475 100%);
}

.course-badge.hybrid {
  background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%);
}

.course-info {
  padding: 16px;
}

.course-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 8px 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.course-desc {
  font-size: 13px;
  color: #909399;
  margin: 0 0 12px 0;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.course-meta {
  display: flex;
  gap: 16px;
  margin-bottom: 12px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #909399;
}

.course-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 12px;
  border-top: 1px solid #ebeef5;
}

.course-rating {
  font-size: 12px;
}

.course-price {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.price {
  font-size: 18px;
  font-weight: bold;
  color: #f56c6c;
}

.original-price {
  font-size: 12px;
  color: #c0c4cc;
  text-decoration: line-through;
}

.free-tag {
  font-size: 16px;
  font-weight: bold;
  color: #67c23a;
}

.course-status {
  position: absolute;
  top: 12px;
  right: 12px;
  padding: 4px 12px;
  font-size: 12px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
}

.course-status.published {
  background: rgba(103, 194, 58, 0.9);
}

.course-status.draft {
  background: rgba(144, 147, 153, 0.9);
}

.course-status.archived {
  background: rgba(156, 163, 175, 0.9);
}

.pagination-container {
  display: flex;
  justify-content: center;
  margin-top: 32px;
}
</style>
