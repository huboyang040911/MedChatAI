<template>
  <div class="login-container">
    <div class="login-box">
      <div class="login-header">
        <div class="logo">
          <el-icon :size="48" color="#409EFF"><ChatDotRound /></el-icon>
        </div>
        <h1 class="title">医疗智能对话系统</h1>
        <p class="subtitle">您的私人医疗助手 7x24小时守护您的健康</p>
      </div>

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        class="login-form"
        @keyup.enter="handleLogin"
      >
        <el-form-item prop="username">
          <el-input
            v-model="form.username"
            placeholder="请输入用户名"
            :prefix-icon="User"
            size="large"
            clearable
          />
        </el-form-item>

        <el-form-item prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="请输入密码"
            :prefix-icon="Lock"
            size="large"
            show-password
            clearable
          />
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            size="large"
            class="login-button"
            :loading="loading"
            @click="handleLogin"
          >
            登录
          </el-button>
        </el-form-item>
      </el-form>

      <div class="login-footer-links">
        <p>还没有账户？<el-link type="primary" @click="goToRegister">立即注册</el-link></p>
      </div>

      <div class="login-tips">
        <p>测试账户：用户名 "admin"，密码 "admin123"</p>
      </div>
    </div>

    <div class="copyright-footer">
      <p>© 2024 LLM Chat. All rights reserved.</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { User, Lock, ChatDotRound } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref<FormInstance>()
const loading = ref(false)

const form = reactive({
  username: '',
  password: '',
})

const rules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, message: '用户名至少3个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少6个字符', trigger: 'blur' },
  ],
}

const handleLogin = async () => {
  if (!formRef.value) return

  // 表单验证
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) {
    return
  }

  loading.value = true

  try {
    // 调用后端登录接口
    const success = await userStore.login(form.username, form.password)

    if (success) {
      // 登录成功，显示成功弹窗
      try {
        await ElMessageBox.alert('登录成功！即将跳转到功能界面。', '登录成功', {
          confirmButtonText: '确定',
          type: 'success',
          center: true,
          showClose: false,
          closeOnClickModal: false,
          closeOnPressEscape: false,
        })
      } catch {
        // 用户关闭弹窗，继续跳转
      }
      router.push('/')
    } else {
      // 登录失败，显示错误弹窗
      try {
        await ElMessageBox.alert('用户名或密码不正确，请重新输入。', '登录失败', {
          confirmButtonText: '确定',
          type: 'error',
          center: true,
          showClose: false,
        })
      } catch {
        // 用户关闭弹窗
      }
      // 清空密码框，保留用户名
      form.password = ''
      // 聚焦到密码输入框
      setTimeout(() => {
        const passwordInput = document.querySelector('input[type="password"]') as HTMLInputElement
        passwordInput?.focus()
      }, 100)
    }
  } catch (error: any) {
    // 网络错误或其他异常
    console.error('登录异常:', error)
    try {
      await ElMessageBox.alert('登录遇到问题，请检查网络连接后重试。', '网络错误', {
        confirmButtonText: '确定',
        type: 'warning',
        center: true,
        showClose: false,
      })
    } catch {
      // 用户关闭弹窗
    }
  } finally {
    loading.value = false
  }
}

const goToRegister = () => {
  router.push('/register')
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px;
}

.login-box {
  width: 100%;
  max-width: 400px;
  background: white;
  border-radius: 16px;
  padding: 40px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.login-header {
  text-align: center;
  margin-bottom: 32px;
}

.logo {
  margin-bottom: 16px;
}

.title {
  font-size: 28px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 8px 0;
}

.subtitle {
  font-size: 14px;
  color: #909399;
  margin: 0;
}

.login-form {
  margin-top: 24px;
}

.login-button {
  width: 100%;
  margin-top: 8px;
}

.login-footer-links {
  margin-top: 24px;
  text-align: center;
}

.login-footer-links p {
  margin: 0;
  font-size: 14px;
  color: #606266;
}

.login-tips {
  margin-top: 16px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
  text-align: center;
}

.login-tips p {
  margin: 0;
  font-size: 13px;
  color: #606266;
}

.copyright-footer {
  margin-top: 32px;
  text-align: center;
}

.copyright-footer p {
  color: rgba(255, 255, 255, 0.7);
  font-size: 13px;
  margin: 0;
}
</style>
