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
/* ============================================
   登录界面 - 医疗专业主题
   设计系统: Accessible & Ethical
   主色调: 医疗蓝 #0891B2 | 健康绿 #22C55E
   ============================================ */

@import url('https://fonts.googleapis.com/css2?family=Figtree:wght@300;400;500;600;700&family=Noto+Sans+SC:wght@300;400;500;700&display=swap');

.login-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  background: linear-gradient(135deg, #f0fdfa 0%, #e0f2fe 50%, #f0f9ff 100%);
  padding: 20px;
  font-family: 'Figtree', 'Noto Sans SC', -apple-system, BlinkMacSystemFont, sans-serif;
  position: relative;
  overflow: hidden;
}

/* 背景装饰元素 */
.login-container::before {
  content: '';
  position: absolute;
  top: -50%;
  right: -20%;
  width: 80%;
  height: 150%;
  background: radial-gradient(ellipse, rgba(8, 145, 178, 0.08) 0%, transparent 70%);
  pointer-events: none;
}

.login-container::after {
  content: '';
  position: absolute;
  bottom: -30%;
  left: -10%;
  width: 60%;
  height: 100%;
  background: radial-gradient(ellipse, rgba(34, 197, 94, 0.06) 0%, transparent 70%);
  pointer-events: none;
}

.login-box {
  width: 100%;
  max-width: 420px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(20px);
  border-radius: 24px;
  padding: 48px 40px;
  box-shadow: 
    0 20px 60px rgba(8, 145, 178, 0.15),
    0 8px 24px rgba(8, 145, 178, 0.1),
    inset 0 1px 0 rgba(255, 255, 255, 0.6);
  border: 1px solid rgba(8, 145, 178, 0.1);
  position: relative;
  z-index: 1;
  animation: loginBoxSlideIn 0.6s cubic-bezier(0.4, 0, 0.2, 1);
}

@keyframes loginBoxSlideIn {
  from {
    opacity: 0;
    transform: translateY(30px) scale(0.98);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.login-header {
  text-align: center;
  margin-bottom: 36px;
}

.logo {
  margin-bottom: 20px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 72px;
  height: 72px;
  background: linear-gradient(135deg, #0891b2 0%, #06b6d4 100%);
  border-radius: 20px;
  box-shadow: 0 8px 24px rgba(8, 145, 178, 0.3);
  animation: logoPulse 2s ease-in-out infinite;
}

@keyframes logoPulse {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.02); }
}

.logo .el-icon {
  color: white;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.1));
}

.title {
  font-size: 30px;
  font-weight: 700;
  background: linear-gradient(135deg, #0891b2 0%, #0e7490 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin: 0 0 10px 0;
  letter-spacing: -0.5px;
}

.subtitle {
  font-size: 15px;
  color: #64748b;
  margin: 0;
  font-weight: 400;
  line-height: 1.5;
}

.login-form {
  margin-top: 28px;
}

/* 输入框样式优化 */
:deep(.login-form .el-input__wrapper) {
  border-radius: 14px;
  box-shadow: 0 2px 8px rgba(8, 145, 178, 0.06);
  border: 1px solid rgba(8, 145, 178, 0.15);
  padding: 4px 16px;
  transition: all 0.25s ease;
}

:deep(.login-form .el-input__wrapper:hover) {
  border-color: rgba(8, 145, 178, 0.3);
  box-shadow: 0 4px 12px rgba(8, 145, 178, 0.1);
}

:deep(.login-form .el-input__wrapper.is-focus) {
  border-color: #0891b2;
  box-shadow: 0 0 0 3px rgba(8, 145, 178, 0.1), 0 4px 16px rgba(8, 145, 178, 0.15);
}

:deep(.login-form .el-input__inner) {
  height: 48px;
  font-size: 15px;
}

:deep(.login-form .el-input__icon) {
  color: #0891b2;
  font-size: 18px;
}

.login-button {
  width: 100%;
  margin-top: 12px;
  height: 52px;
  background: linear-gradient(135deg, #0891b2 0%, #06b6d4 100%);
  border: none;
  border-radius: 14px;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0.5px;
  box-shadow: 0 4px 16px rgba(8, 145, 178, 0.3);
  transition: all 0.25s ease;
}

.login-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(8, 145, 178, 0.4);
  background: linear-gradient(135deg, #0e7490 0%, #0891b2 100%);
}

.login-button:active {
  transform: translateY(0);
}

.login-footer-links {
  margin-top: 28px;
  text-align: center;
}

.login-footer-links p {
  margin: 0;
  font-size: 14px;
  color: #64748b;
}

.login-footer-links .el-link {
  font-weight: 500;
  color: #0891b2;
  transition: all 0.2s ease;
}

.login-footer-links .el-link:hover {
  color: #0e7490;
}

.login-tips {
  margin-top: 20px;
  padding: 14px 18px;
  background: linear-gradient(135deg, rgba(34, 197, 94, 0.08) 0%, rgba(8, 145, 178, 0.06) 100%);
  border-radius: 12px;
  text-align: center;
  border: 1px solid rgba(34, 197, 94, 0.15);
}

.login-tips p {
  margin: 0;
  font-size: 13px;
  color: #0e7490;
  font-weight: 500;
}

.copyright-footer {
  margin-top: 32px;
  text-align: center;
  position: relative;
  z-index: 1;
}

.copyright-footer p {
  color: #64748b;
  font-size: 13px;
  margin: 0;
  opacity: 0.8;
}
</style>
