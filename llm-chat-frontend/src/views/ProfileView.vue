<template>
  <div class="profile-container">
    <!-- 顶部导航栏 -->
    <div class="profile-header">
      <div class="header-left">
        <el-button type="primary" text @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          返回聊天
        </el-button>
      </div>
      <h1 class="header-title">用户信息</h1>
      <div class="header-right">
        <el-button type="primary" @click="handleSave" :loading="saving">
          <el-icon><Check /></el-icon>
          保存修改
        </el-button>
      </div>
    </div>

    <!-- 主要内容区 -->
    <div class="profile-content">
      <el-card class="profile-card">
        <template #header>
          <div class="card-header">
            <span>基本信息</span>
            <el-tag v-if="isEditing" type="warning">编辑中</el-tag>
          </div>
        </template>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="left"
          label-width="100px"
          class="profile-form"
        >
          <!-- 头像 -->
          <el-form-item label="头像">
            <div class="avatar-section">
              <el-avatar
                :size="100"
                :src="avatarUrl"
                class="user-avatar"
              >
                <el-icon :size="40"><UserFilled /></el-icon>
              </el-avatar>
              <el-upload
                class="avatar-uploader"
                action="#"
                :auto-upload="false"
                :show-file-list="false"
                :on-change="handleAvatarChange"
                accept=".jpg,.jpeg,.png,.gif,.webp"
              >
                <el-button type="primary" text>
                  <el-icon><Upload /></el-icon>
                  更换头像
                </el-button>
              </el-upload>
            </div>
          </el-form-item>

          <!-- 用户名（只读） -->
          <el-form-item label="用户名">
            <el-input v-model="form.username" disabled />
          </el-form-item>

          <!-- 昵称 -->
          <el-form-item label="昵称" prop="nickname">
            <el-input
              v-model="form.nickname"
              placeholder="请输入昵称"
              maxlength="50"
              show-word-limit
            />
          </el-form-item>

          <!-- 年龄 -->
          <el-form-item label="年龄" prop="age">
            <el-input-number
              v-model="form.age"
              :min="1"
              :max="150"
              placeholder="请输入年龄"
            />
          </el-form-item>

          <!-- 性别 -->
          <el-form-item label="性别" prop="gender">
            <el-select v-model="form.gender" placeholder="请选择性别">
              <el-option label="男" value="男" />
              <el-option label="女" value="女" />
              <el-option label="其他" value="其他" />
              <el-option label="保密" value="保密" />
            </el-select>
          </el-form-item>

          <!-- 既往病史 -->
          <el-form-item label="既往病史" prop="pmh">
            <el-input
              v-model="form.pmh"
              type="textarea"
              :rows="4"
              placeholder="请简要描述您的既往病史、过敏史、长期用药情况等（最多2000字符）"
              maxlength="2000"
              show-word-limit
            />
          </el-form-item>

          <!-- 注册时间（只读） -->
          <el-form-item label="注册时间">
            <el-input v-model="form.created_at" disabled />
          </el-form-item>
        </el-form>
      </el-card>

      <!-- 提示信息 -->
      <el-card class="tips-card">
        <template #header>
          <div class="card-header">
            <span>💡 使用提示</span>
          </div>
        </template>
        <div class="tips-content">
          <p>1. <strong>昵称</strong>：AI助手将使用此昵称称呼您</p>
          <p>2. <strong>年龄和性别</strong>：用于AI提供更精准的健康建议</p>
          <p>3. <strong>既往病史</strong>：在医疗咨询时，AI会参考您的病史信息</p>
          <p>4. 您可以在聊天界面选择是否让AI参考您的个人信息</p>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules, UploadFile } from 'element-plus'
import {
  ArrowLeft,
  Check,
  UserFilled,
  Upload,
} from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref<FormInstance>()
const saving = ref(false)
const isEditing = ref(false)

// 头像文件
const avatarFile = ref<File | null>(null)

// 表单数据
const form = reactive({
  username: '',
  nickname: '',
  age: undefined as number | undefined,
  gender: '',
  pmh: '',
  created_at: '',
  avatar: '',
})

// 头像URL
const avatarUrl = computed(() => {
  if (avatarFile.value) {
    return URL.createObjectURL(avatarFile.value)
  }
  if (form.avatar) {
    // 如果是相对路径，拼接完整URL
    if (form.avatar.startsWith('/')) {
      return `http://localhost:8000${form.avatar}`
    }
    return form.avatar
  }
  return ''
})

// 表单验证规则
const rules: FormRules = {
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

// 加载用户信息
const loadUserInfo = () => {
  const user = userStore.user
  if (user) {
    form.username = user.username || ''
    form.nickname = user.nickname || ''
    form.age = user.age
    form.gender = user.gender || ''
    form.pmh = user.pmh || ''
    form.avatar = user.avatar || ''
    form.created_at = user.created_at
      ? new Date(user.created_at).toLocaleString('zh-CN')
      : ''
  }
}

// 处理头像更换
const handleAvatarChange = (file: UploadFile) => {
  const rawFile = file.raw
  if (!rawFile) return

  // 检查文件类型
  const allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
  if (!allowedTypes.includes(rawFile.type)) {
    ElMessage.error('请上传 JPG、PNG、GIF 或 WebP 格式的图片')
    return
  }

  // 检查文件大小 (5MB)
  const maxSize = 5 * 1024 * 1024
  if (rawFile.size > maxSize) {
    ElMessage.error('图片大小不能超过5MB')
    return
  }

  avatarFile.value = rawFile
  isEditing.value = true
  ElMessage.success('头像已选择，点击保存修改后生效')
}

// 保存修改
const handleSave = async () => {
  if (!formRef.value) return

  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) {
    ElMessage.warning('请检查表单信息')
    return
  }

  saving.value = true

  try {
    // 如果有新头像，先上传头像
    if (avatarFile.value) {
      const avatarUrl = await userStore.uploadAvatar(avatarFile.value)
      if (avatarUrl) {
        form.avatar = avatarUrl
      }
    }

    // 更新用户信息
    const success = await userStore.updateProfile({
      nickname: form.nickname,
      age: form.age,
      gender: form.gender,
      pmh: form.pmh,
    })

    if (success) {
      await ElMessageBox.alert('用户信息保存成功！', '保存成功', {
        confirmButtonText: '确定',
        type: 'success',
        center: true,
        showClose: false,
      })
      isEditing.value = false
      avatarFile.value = null
      // 重新加载用户信息，确保头像等数据最新
      await userStore.fetchUserInfo()
      loadUserInfo()
    } else {
      await ElMessageBox.alert('保存失败，请重试。', '保存失败', {
        confirmButtonText: '确定',
        type: 'error',
        center: true,
        showClose: false,
      })
    }
  } catch (error: any) {
    console.error('保存失败:', error)
    await ElMessageBox.alert('保存失败，请检查网络连接。', '错误', {
      confirmButtonText: '确定',
      type: 'error',
      center: true,
      showClose: false,
    })
  } finally {
    saving.value = false
  }
}

// 返回聊天页面
const goBack = () => {
  if (isEditing.value) {
    ElMessageBox.confirm('您有未保存的修改，确定要返回吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
      center: true,
    })
      .then(() => {
        router.push('/')
      })
      .catch(() => {
        // 用户取消
      })
  } else {
    router.push('/')
  }
}

// 监听表单变化
const watchForm = () => {
  isEditing.value = true
}

// 页面加载时获取用户信息
onMounted(() => {
  loadUserInfo()
})
</script>

<style scoped>
/* ============================================
   用户信息界面 - 医疗专业主题
   设计系统: Accessible & Ethical
   主色调: 医疗蓝 #0891B2 | 健康绿 #22C55E
   ============================================ */

@import url('https://fonts.googleapis.com/css2?family=Figtree:wght@300;400;500;600;700&family=Noto+Sans+SC:wght@300;400;500;700&display=swap');

.profile-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #f0fdfa 0%, #e0f2fe 100%);
  font-family: 'Figtree', 'Noto Sans SC', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* ============================================
   顶部导航栏 - 医疗主题
   ============================================ */
.profile-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 32px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(8, 145, 178, 0.1);
  position: sticky;
  top: 0;
  z-index: 100;
  box-shadow: 0 2px 16px rgba(8, 145, 178, 0.06);
}

.header-left,
.header-right {
  flex: 1;
}

.header-right {
  display: flex;
  justify-content: flex-end;
}

.header-title {
  font-size: 22px;
  font-weight: 700;
  background: linear-gradient(135deg, #0891b2 0%, #0e7490 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin: 0;
  letter-spacing: -0.3px;
}

/* 返回按钮样式 */
:deep(.header-left .el-button) {
  color: #64748b;
  font-weight: 500;
  transition: all 0.2s ease;
}

:deep(.header-left .el-button:hover) {
  color: #0891b2;
  background: rgba(8, 145, 178, 0.08);
}

/* 保存按钮样式 */
:deep(.header-right .el-button) {
  background: linear-gradient(135deg, #0891b2 0%, #06b6d4 100%);
  border: none;
  border-radius: 10px;
  padding: 10px 20px;
  font-weight: 500;
  box-shadow: 0 4px 14px rgba(8, 145, 178, 0.25);
  transition: all 0.25s ease;
}

:deep(.header-right .el-button:hover) {
  transform: translateY(-1px);
  box-shadow: 0 6px 20px rgba(8, 145, 178, 0.35);
  background: linear-gradient(135deg, #0e7490 0%, #0891b2 100%);
}

/* ============================================
   主内容区 - 卡片样式
   ============================================ */
.profile-content {
  max-width: 800px;
  margin: 0 auto;
  padding: 32px 24px;
}

.profile-card {
  margin-bottom: 28px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 20px;
  border: 1px solid rgba(8, 145, 178, 0.1);
  box-shadow: 0 8px 32px rgba(8, 145, 178, 0.08);
  overflow: hidden;
  animation: cardSlideIn 0.5s cubic-bezier(0.4, 0, 0.2, 1);
}

@keyframes cardSlideIn {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

:deep(.profile-card .el-card__header) {
  background: linear-gradient(135deg, rgba(8, 145, 178, 0.06) 0%, rgba(34, 211, 238, 0.04) 100%);
  border-bottom: 1px solid rgba(8, 145, 178, 0.08);
  padding: 18px 24px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
  font-size: 16px;
  color: #0f172a;
}

:deep(.card-header .el-tag) {
  border-radius: 8px;
  font-weight: 500;
}

.profile-form {
  max-width: 600px;
  padding: 8px 0;
}

/* ============================================
   表单元素样式 - 医疗主题
   ============================================ */
:deep(.profile-form .el-form-item__label) {
  font-weight: 600;
  color: #334155;
  font-size: 14px;
}

:deep(.profile-form .el-input__wrapper) {
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(8, 145, 178, 0.06);
  border: 1px solid rgba(8, 145, 178, 0.12);
  transition: all 0.25s ease;
}

:deep(.profile-form .el-input__wrapper:hover) {
  border-color: rgba(8, 145, 178, 0.25);
  box-shadow: 0 4px 12px rgba(8, 145, 178, 0.1);
}

:deep(.profile-form .el-input__wrapper.is-focus) {
  border-color: #0891b2;
  box-shadow: 0 0 0 3px rgba(8, 145, 178, 0.1), 0 4px 16px rgba(8, 145, 178, 0.12);
}

:deep(.profile-form .el-textarea__inner) {
  border-radius: 12px;
  border: 1px solid rgba(8, 145, 178, 0.12);
  box-shadow: 0 2px 8px rgba(8, 145, 178, 0.06);
  padding: 12px 16px;
  transition: all 0.25s ease;
}

:deep(.profile-form .el-textarea__inner:hover) {
  border-color: rgba(8, 145, 178, 0.25);
  box-shadow: 0 4px 12px rgba(8, 145, 178, 0.1);
}

:deep(.profile-form .el-textarea__inner:focus) {
  border-color: #0891b2;
  box-shadow: 0 0 0 3px rgba(8, 145, 178, 0.1), 0 4px 16px rgba(8, 145, 178, 0.12);
}

:deep(.profile-form .el-input-number .el-input__wrapper) {
  border-radius: 12px;
}

:deep(.profile-form .el-select .el-input__wrapper) {
  border-radius: 12px;
}

/* ============================================
   头像区域 - 医疗主题
   ============================================ */
.avatar-section {
  display: flex;
  align-items: center;
  gap: 20px;
}

.user-avatar {
  border: 3px solid rgba(8, 145, 178, 0.15);
  box-shadow: 0 4px 16px rgba(8, 145, 178, 0.15);
  transition: all 0.25s ease;
}

.user-avatar:hover {
  border-color: rgba(8, 145, 178, 0.3);
  box-shadow: 0 6px 20px rgba(8, 145, 178, 0.2);
  transform: scale(1.02);
}

.avatar-uploader {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

:deep(.avatar-uploader .el-button) {
  color: #0891b2;
  font-weight: 500;
  transition: all 0.2s ease;
}

:deep(.avatar-uploader .el-button:hover) {
  color: #0e7490;
  background: rgba(8, 145, 178, 0.08);
}

/* ============================================
   提示卡片 - 医疗主题
   ============================================ */
.tips-card {
  background: linear-gradient(135deg, rgba(34, 197, 94, 0.08) 0%, rgba(8, 145, 178, 0.06) 100%);
  border: 1px solid rgba(34, 197, 94, 0.2);
  border-radius: 20px;
  box-shadow: 0 8px 32px rgba(34, 197, 94, 0.08);
  animation: cardSlideIn 0.5s cubic-bezier(0.4, 0, 0.2, 1) 0.1s both;
}

:deep(.tips-card .el-card__header) {
  background: linear-gradient(135deg, rgba(34, 197, 94, 0.1) 0%, rgba(8, 145, 178, 0.06) 100%);
  border-bottom: 1px solid rgba(34, 197, 94, 0.15);
  padding: 18px 24px;
}

.tips-content {
  color: #475569;
  line-height: 2;
  font-size: 14px;
}

.tips-content p {
  margin: 0;
  padding: 4px 0;
}

.tips-content strong {
  color: #0891b2;
  font-weight: 600;
}

/* ============================================
   响应式布局
   ============================================ */
@media (max-width: 768px) {
  .profile-header {
    padding: 12px 16px;
  }
  
  .header-title {
    font-size: 18px;
  }
  
  .profile-content {
    padding: 20px 16px;
  }
  
  .profile-card {
    border-radius: 16px;
  }
  
  .avatar-section {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
}
</style>, 178, 0.1), 0 4px 16px rgba(8, 145
