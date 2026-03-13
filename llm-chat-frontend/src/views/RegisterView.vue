<template>
  <div class="register-container">
    <div class="register-box">
      <div class="register-header">
        <div class="logo">
          <el-icon :size="48" color="#409EFF"><ChatDotRound /></el-icon>
        </div>
        <h1 class="title">创建账户</h1>
        <p class="subtitle">填写以下信息完成注册</p>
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
          <h3 class="section-title">账号信息</h3>
          
          <el-form-item label="用户名" prop="username">
            <el-input
              v-model="form.username"
              placeholder="请输入用户名（3-50字符）"
              :prefix-icon="User"
              size="large"
              clearable
            />
          </el-form-item>

          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="请输入密码（6-100字符）"
              :prefix-icon="Lock"
              size="large"
              show-password
              clearable
            />
          </el-form-item>

          <el-form-item label="确认密码" prop="confirmPassword">
            <el-input
              v-model="form.confirmPassword"
              type="password"
              placeholder="请再次输入密码"
              :prefix-icon="Lock"
              size="large"
              show-password
              clearable
            />
          </el-form-item>
        </div>

        <!-- 基本信息 -->
        <div class="form-section">
          <h3 class="section-title">基本信息</h3>
          
          <el-form-item label="昵称" prop="nickname">
            <el-input
              v-model="form.nickname"
              placeholder="请输入昵称（AI将用此称呼您）"
              :prefix-icon="Avatar"
              size="large"
              clearable
            />
          </el-form-item>

          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item label="年龄" prop="age">
                <el-input-number
                  v-model="form.age"
                  :min="1"
                  :max="150"
                  placeholder="年龄"
                  size="large"
                  style="width: 100%"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="性别" prop="gender">
                <el-select
                  v-model="form.gender"
                  placeholder="请选择"
                  size="large"
                  style="width: 100%"
                >
                  <el-option label="男" value="男" />
                  <el-option label="女" value="女" />
                  <el-option label="其他" value="其他" />
                  <el-option label="保密" value="保密" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
        </div>

        <!-- 健康信息（可选） -->
        <div class="form-section">
          <h3 class="section-title">
            健康信息
            <span class="optional-tag">可选</span>
          </h3>
          
          <el-form-item label="既往病史" prop="pmh">
            <el-input
              v-model="form.pmh"
              type="textarea"
              :rows="4"
              placeholder="请简要描述您的既往病史、过敏史、长期用药情况等（最多2000字符）&#10;例如：高血压病史5年，服用降压药控制良好；对青霉素过敏..."
              size="large"
              maxlength="2000"
              show-word-limit
            />
          </el-form-item>
        </div>

        <el-form-item>
          <el-button
            type="primary"
            size="large"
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
.register-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px;
}

.register-box {
  width: 100%;
  max-width: 480px;
  background: white;
  border-radius: 16px;
  padding: 40px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  max-height: 90vh;
  overflow-y: auto;
}

.register-header {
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

.register-form {
  margin-top: 24px;
}

.form-section {
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid #ebeef5;
}

.form-section:last-of-type {
  border-bottom: none;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 16px 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.optional-tag {
  font-size: 12px;
  font-weight: normal;
  color: #909399;
  background: #f5f7fa;
  padding: 2px 8px;
  border-radius: 4px;
}

.register-button {
  width: 100%;
  margin-top: 8px;
}

.register-footer {
  margin-top: 24px;
  text-align: center;
}

.register-footer p {
  margin: 0;
  font-size: 14px;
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

/* 滚动条样式 */
.register-box::-webkit-scrollbar {
  width: 6px;
}

.register-box::-webkit-scrollbar-thumb {
  background: #c0c4cc;
  border-radius: 3px;
}

.register-box::-webkit-scrollbar-track {
  background: transparent;
}

/* 响应式适配 */
@media (max-width: 480px) {
  .register-box {
    padding: 24px 20px;
    max-height: 95vh;
  }
  
  .title {
    font-size: 24px;
  }
}
</style>
