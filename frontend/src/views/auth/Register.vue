<template>
  <div class="register-container">
    <div class="register-card">
      <div class="register-header">
        <el-icon class="logo"><VideoCamera /></el-icon>
        <h1 class="title">创建账号</h1>
        <p class="subtitle">加入在线教育平台，开启学习之旅</p>
      </div>
      
      <el-form
        ref="registerFormRef"
        :model="registerForm"
        :rules="registerRules"
        class="register-form"
        label-position="top"
        @submit.prevent="handleRegister"
      >
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="姓氏" prop="last_name">
              <el-input
                v-model="registerForm.last_name"
                placeholder="请输入姓氏"
                size="large"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="名字" prop="first_name">
              <el-input
                v-model="registerForm.first_name"
                placeholder="请输入名字"
                size="large"
              />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="邮箱地址" prop="email">
          <el-input
            v-model="registerForm.email"
            placeholder="请输入邮箱地址"
            prefix-icon="Message"
            size="large"
          />
        </el-form-item>
        
        <el-form-item label="角色类型" prop="role">
          <el-radio-group v-model="registerForm.role" size="large">
            <el-radio value="student">
              <el-icon class="role-icon"><User /></el-icon>
              我是学生
            </el-radio>
            <el-radio value="teacher">
              <el-icon class="role-icon"><Avatar /></el-icon>
              我是教师
            </el-radio>
          </el-radio-group>
        </el-form-item>
        
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="registerForm.password"
            type="password"
            placeholder="请输入密码（至少6位）"
            prefix-icon="Lock"
            :show-password="true"
            size="large"
          />
        </el-form-item>
        
        <el-form-item label="确认密码" prop="password_confirm">
          <el-input
            v-model="registerForm.password_confirm"
            type="password"
            placeholder="请再次输入密码"
            prefix-icon="Lock"
            :show-password="true"
            size="large"
          />
        </el-form-item>
        
        <el-form-item>
          <el-checkbox v-model="registerForm.agree">
            我已阅读并同意 <el-link type="primary">用户协议</el-link> 和 <el-link type="primary">隐私政策</el-link>
          </el-checkbox>
        </el-form-item>
        
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="register-btn"
            @click="handleRegister"
          >
            {{ loading ? '注册中...' : '创建账号' }}
          </el-button>
        </el-form-item>
      </el-form>
      
      <div class="register-footer">
        <p>已有账号？<el-link type="primary" @click="router.push('/login')">立即登录</el-link></p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { VideoCamera, Message, Lock, User, Avatar } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const registerFormRef = ref(null)
const loading = ref(false)

const validatePasswordConfirm = (rule, value, callback) => {
  if (value !== registerForm.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const registerForm = reactive({
  email: '',
  password: '',
  password_confirm: '',
  first_name: '',
  last_name: '',
  role: 'student',
  agree: false
})

const registerRules = {
  email: [
    { required: true, message: '请输入邮箱地址', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱地址', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ],
  password_confirm: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: validatePasswordConfirm, trigger: 'blur' }
  ],
  first_name: [
    { required: true, message: '请输入名字', trigger: 'blur' }
  ],
  last_name: [
    { required: true, message: '请输入姓氏', trigger: 'blur' }
  ],
  role: [
    { required: true, message: '请选择角色类型', trigger: 'change' }
  ]
}

const handleRegister = async () => {
  if (!registerFormRef.value) return
  
  if (!registerForm.agree) {
    ElMessage.warning('请先阅读并同意用户协议和隐私政策')
    return
  }
  
  await registerFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        await authStore.register({
          email: registerForm.email,
          password: registerForm.password,
          password_confirm: registerForm.password_confirm,
          first_name: registerForm.first_name,
          last_name: registerForm.last_name,
          role: registerForm.role
        })
        ElMessage.success('注册成功')
        router.push('/dashboard')
      } catch (error) {
        const message = error.response?.data?.detail || '注册失败，请稍后重试'
        ElMessage.error(message)
      } finally {
        loading.value = false
      }
    }
  })
}
</script>

<style scoped>
.register-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 40px 20px;
}

.register-card {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 16px;
  padding: 40px;
  width: 100%;
  max-width: 520px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.register-header {
  text-align: center;
  margin-bottom: 32px;
}

.logo {
  font-size: 40px;
  color: #409eff;
  margin-bottom: 12px;
}

.title {
  font-size: 22px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 6px;
}

.subtitle {
  font-size: 14px;
  color: #909399;
}

.role-icon {
  margin-right: 6px;
}

.register-btn {
  width: 100%;
  font-weight: 500;
}

.register-footer {
  text-align: center;
  color: #909399;
  font-size: 14px;
}

:deep(.el-radio) {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  border: 2px solid #dcdfe6;
  border-radius: 8px;
  margin-right: 12px;
  transition: all 0.3s;
}

:deep(.el-radio.is-checked) {
  border-color: #409eff;
  background: #ecf5ff;
}

:deep(.el-radio .el-radio__label) {
  display: flex;
  align-items: center;
}
</style>
