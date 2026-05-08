<template>
  <div class="register-container">
    <div class="register-box">
      <div class="register-header">
        <div class="logo">
          <el-icon :size="36" color="#409EFF"><ChatDotRound /></el-icon>
        </div>
        <h1 class="title">创建账户</h1>
        <p class="subtitle">填写信息完成注册</p>
      </div>

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        class="register-form"
        label-position="top"
        @keyup.enter="handleRegister"
      >
        <!-- 账号信息 -->
        <div class="form-section">
          <div class="form-row">
            <el-form-item label="用户名" prop="username" class="compact-item">
              <el-input
                v-model="form.username"
                placeholder="用户名（3-50字符）"
                :prefix-icon="User"
                size="default"
                clearable
              />
            </el-form-item>
          </div>

          <div class="form-row two-col">
            <el-form-item label="密码" prop="password" class="compact-item">
              <el-input
                v-model="form.password"
                type="password"
                placeholder="密码（6-100字符）"
                :prefix-icon="Lock"
                size="default"
                show-password
                clearable
              />
            </el-form-item>

            <el-form-item label="确认密码" prop="confirmPassword" class="compact-item">
              <el-input
                v-model="form.confirmPassword"
                type="password"
                placeholder="再次输入密码"
                :prefix-icon="Lock"
                size="default"
                show-password
                clearable
              />
            </el-form-item>
          </div>
        </div>

        <!-- 基本信息 -->
        <div class="form-section">
          <div class="form-row three-col">
            <el-form-item label="昵称" prop="nickname" class="compact-item">
              <el-input
                v-model="form.nickname"
                placeholder="您的称呼"
                :prefix-icon="Avatar"
                size="default"
                clearable
              />
            </el-form-item>

            <el-form-item label="年龄" prop="age" class="compact-item">
              <el-input-number
                v-model="form.age"
                :min="1"
                :max="150"
                placeholder="年龄"
                size="default"
                style="width: 100%"
              />
            </el-form-item>

            <el-form-item label="性别" prop="gender" class="compact-item">
              <el-select
                v-model="form.gender"
                placeholder="请选择"
                size="default"
                style="width: 100%"
              >
                <el-option label="男" value="男" />
                <el-option label="女" value="女" />
                <el-option label="其他" value="其他" />
                <el-option label="保密" value="保密" />
              </el-select>
            </el-form-item>
          </div>
        </div>

        <!-- 健康信息（可选） -->
        <div class="form-section">
          <el-form-item label="既往病史（可选）" prop="pmh" class="compact-item">
            <el-input
              v-model="form.pmh"
              type="textarea"
              :rows="2"
              placeholder="病史、过敏史、用药情况等"
              size="default"
              maxlength="2000"
              show-word-limit
            />
          </el-form-item>
        </div>

        <el-form-item class="button-item">
          <el-button
            type="primary"
            size="default"
            class="register-button"
            :loading="loading"
            @click="handleRegister"
          >
            注册
          </el-button>
        </el-form-item>
      </el-form>

      <div class="register-footer">
        <p>已有账户？<el-link type="primary" @click="goToLogin">立即登录</el-link></p>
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
import { User, Lock, ChatDotRound, Avatar } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref<FormInstance>()
const loading = ref(false)

const form = reactive({
  username: '',
  password: '',
  confirmPassword: '',
  nickname: '',
  age: undefined as number | undefined,
  gender: '',
  pmh: '',
})

// 自定义验证：确认密码
const validateConfirmPassword = (rule: any, value: string, callback: any) => {
  if (value === '') {
    callback(new Error('请再次输入密码'))
  } else if (value !== form.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const rules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '用户名长度应为3-50字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 100, message: '密码长度应为6-100字符', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, validator: validateConfirmPassword, trigger: 'blur' },
  ],
  nickname: [
    { required: true, message: '请输入昵称', trigger: 'blur' },
    { min: 1, max: 50, message: '昵称长度应为1-50字符', trigger: 'blur' },
  ],
  age: [
    { required: true, message: '请输入年龄', trigger: 'blur' },
    { type: 'number', min: 1, max: 150, message: '年龄应在1-150之间', trigger: 'blur' },
  ],
  gender: [
    { required: true, message: '请选择性别', trigger: 'change' },
  ],
  pmh: [
    { max: 2000, message: '既往病史最多2000字符', trigger: 'blur' },
  ],
}

const handleRegister = async () => {
  if (!formRef.value) return

  // 表单验证
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) {
    await ElMessageBox.alert('请填写所有必填信息', '提示', {
      confirmButtonText: '确定',
      type: 'warning',
      center: true,
      showClose: false,
    })
    return
  }

  loading.value = true

  try {
    // 调用注册接口
    const result = await userStore.register({
      username: form.username,
      password: form.password,
      nickname: form.nickname,
      age: form.age!,
      gender: form.gender,
      pmh: form.pmh || undefined,
    })

    if (result.success) {
      // 注册成功，显示成功弹窗
      try {
        await ElMessageBox.alert('注册成功！即将跳转到功能界面。', '注册成功', {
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
      // 注册失败，友好提示
      if (result.message?.includes('已存在')) {
        try {
          await ElMessageBox.alert('该用户名已存在，已为您自动登录。', '用户已存在', {
            confirmButtonText: '确定',
            type: 'info',
            center: true,
            showClose: false,
          })
        } catch {
          // 用户关闭弹窗
        }
        router.push('/')
      } else {
        await ElMessageBox.alert(result.message || '注册失败，请检查信息后重试。', '注册失败', {
          confirmButtonText: '确定',
          type: 'error',
          center: true,
          showClose: false,
        })
      }
    }
  } catch (error: any) {
    // 网络错误或其他异常
    console.error('注册异常:', error)
    await ElMessageBox.alert('注册遇到问题，请检查网络连接后重试。', '网络错误', {
      confirmButtonText: '确定',
      type: 'warning',
      center: true,
      showClose: false,
    })
  } finally {
    loading.value = false
  }
}

const goToLogin = () => {
  router.push('/login')
}
</script>

<style scoped>
/* ============================================
   注册界面 - 医疗专业主题（紧凑版）
   设计系统: Accessible & Ethical
   主色调: 医疗蓝 #0891B2 | 健康绿 #22C55E
   ============================================ */

@import url('https://fonts.googleapis.com/css2?family=Figtree:wght@300;400;500;600;700&family=Noto+Sans+SC:wght@300;400;500;700&display=swap');

.register-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  background: linear-gradient(135deg, #f0fdfa 0%, #e0f2fe 50%, #f0f9ff 100%);
  padding: 16px;
  font-family: 'Figtree', 'Noto Sans SC', -apple-system, BlinkMacSystemFont, sans-serif;
  position: relative;
  overflow: hidden;
}

/* 背景装饰元素 */
.register-container::before {
  content: '';
  position: absolute;
  top: -50%;
  right: -20%;
  width: 80%;
  height: 150%;
  background: radial-gradient(ellipse, rgba(8, 145, 178, 0.08) 0%, transparent 70%);
  pointer-events: none;
}

.register-container::after {
  content: '';
  position: absolute;
  bottom: -30%;
  left: -10%;
  width: 60%;
  height: 100%;
  background: radial-gradient(ellipse, rgba(34, 197, 94, 0.06) 0%, transparent 70%);
  pointer-events: none;
}

.register-box {
  width: 100%;
  max-width: 560px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(20px);
  border-radius: 20px;
  padding: 28px 32px;
  box-shadow: 
    0 20px 60px rgba(8, 145, 178, 0.15),
    0 8px 24px rgba(8, 145, 178, 0.1),
    inset 0 1px 0 rgba(255, 255, 255, 0.6);
  border: 1px solid rgba(8, 145, 178, 0.1);
  position: relative;
  z-index: 1;
  animation: registerBoxSlideIn 0.6s cubic-bezier(0.4, 0, 0.2, 1);
}

@keyframes registerBoxSlideIn {
  from {
    opacity: 0;
    transform: translateY(30px) scale(0.98);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.register-header {
  text-align: center;
  margin-bottom: 20px;
}

.logo {
  margin-bottom: 12px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 56px;
  height: 56px;
  background: linear-gradient(135deg, #0891b2 0%, #06b6d4 100%);
  border-radius: 16px;
  box-shadow: 0 6px 20px rgba(8, 145, 178, 0.3);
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
  font-size: 24px;
  font-weight: 700;
  background: linear-gradient(135deg, #0891b2 0%, #0e7490 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin: 0 0 6px 0;
  letter-spacing: -0.5px;
}

.subtitle {
  font-size: 13px;
  color: #64748b;
  margin: 0;
  font-weight: 400;
}

.register-form {
  margin-top: 0;
}

.form-section {
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(8, 145, 178, 0.08);
}

.form-section:last-of-type {
  border-bottom: none;
  margin-bottom: 12px;
}

.form-row {
  display: flex;
  gap: 16px;
}

.form-row.two-col > .el-form-item {
  flex: 1;
}

.form-row.three-col > .el-form-item {
  flex: 1;
}

/* 输入框样式优化 */
:deep(.register-form .el-input__wrapper) {
  border-radius: 10px;
  box-shadow: 0 2px 6px rgba(8, 145, 178, 0.06);
  border: 1px solid rgba(8, 145, 178, 0.15);
  padding: 2px 12px;
  transition: all 0.25s ease;
}

:deep(.register-form .el-input__wrapper:hover) {
  border-color: rgba(8, 145, 178, 0.3);
  box-shadow: 0 3px 10px rgba(8, 145, 178, 0.1);
}

:deep(.register-form .el-input__wrapper.is-focus) {
  border-color: #0891b2;
  box-shadow: 0 0 0 3px rgba(8, 145, 178, 0.1), 0 4px 12px rgba(8, 145, 178, 0.15);
}

:deep(.register-form .el-input__inner) {
  height: 38px;
  font-size: 14px;
}

:deep(.register-form .el-input__icon) {
  color: #0891b2;
  font-size: 16px;
}

:deep(.register-form .el-form-item__label) {
  color: #475569;
  font-weight: 500;
  font-size: 13px;
  padding-bottom: 2px;
  line-height: 1.4;
}

:deep(.compact-item) {
  margin-bottom: 12px;
}

:deep(.compact-item:last-child) {
  margin-bottom: 0;
}

/* 数字输入框样式 */
:deep(.register-form .el-input-number) {
  width: 100%;
}

:deep(.register-form .el-input-number .el-input__wrapper) {
  padding-left: 12px;
  padding-right: 12px;
}

/* 选择器样式 */
:deep(.register-form .el-select .el-input__wrapper) {
  border-radius: 10px;
}

/* 文本域样式 */
:deep(.register-form .el-textarea__inner) {
  border-radius: 10px;
  border: 1px solid rgba(8, 145, 178, 0.15);
  box-shadow: 0 2px 6px rgba(8, 145, 178, 0.06);
  padding: 8px 12px;
  font-size: 14px;
  transition: all 0.25s ease;
  min-height: 60px !important;
}

:deep(.register-form .el-textarea__inner:hover) {
  border-color: rgba(8, 145, 178, 0.3);
  box-shadow: 0 3px 10px rgba(8, 145, 178, 0.1);
}

:deep(.register-form .el-textarea__inner:focus) {
  border-color: #0891b2;
  box-shadow: 0 0 0 3px rgba(8, 145, 178, 0.1), 0 4px 12px rgba(8, 145, 178, 0.15);
}

:deep(.register-form .el-textarea .el-input__count) {
  font-size: 11px;
  color: #94a3b8;
}

.button-item {
  margin-bottom: 0;
  margin-top: 4px;
}

.register-button {
  width: 100%;
  height: 42px;
  background: linear-gradient(135deg, #0891b2 0%, #06b6d4 100%);
  border: none;
  border-radius: 10px;
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.5px;
  box-shadow: 0 4px 12px rgba(8, 145, 178, 0.3);
  transition: all 0.25s ease;
}

.register-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(8, 145, 178, 0.4);
  background: linear-gradient(135deg, #0e7490 0%, #0891b2 100%);
}

.register-button:active {
  transform: translateY(0);
}

.register-footer {
  margin-top: 16px;
  text-align: center;
}

.register-footer p {
  margin: 0;
  font-size: 13px;
  color: #64748b;
}

.register-footer .el-link {
  font-weight: 500;
  color: #0891b2;
  transition: all 0.2s ease;
  font-size: 13px;
}

.register-footer .el-link:hover {
  color: #0e7490;
}

.copyright-footer {
  margin-top: 20px;
  text-align: center;
  position: relative;
  z-index: 1;
}

.copyright-footer p {
  color: #64748b;
  font-size: 12px;
  margin: 0;
  opacity: 0.8;
}

/* 响应式适配 */
@media (max-width: 640px) {
  .register-box {
    padding: 20px 20px;
    border-radius: 16px;
  }
  
  .form-row.two-col,
  .form-row.three-col {
    flex-direction: column;
    gap: 0;
  }
  
  .title {
    font-size: 22px;
  }
  
  .logo {
    width: 48px;
    height: 48px;
  }
}

@media (max-width: 480px) {
  .register-container {
    padding: 12px;
  }
  
  .register-box {
    padding: 16px 16px;
  }
  
  :deep(.compact-item) {
    margin-bottom: 10px;
  }
}
</style>
