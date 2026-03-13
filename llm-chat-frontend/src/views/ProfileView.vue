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
.profile-container {
  min-height: 100vh;
  background: #f5f7fa;
}

.profile-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 24px;
  background: white;
  border-bottom: 1px solid #e4e7ed;
  position: sticky;
  top: 0;
  z-index: 100;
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
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.profile-content {
  max-width: 800px;
  margin: 0 auto;
  padding: 24px;
}

.profile-card {
  margin-bottom: 24px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
}

.profile-form {
  max-width: 600px;
}

.avatar-section {
  display: flex;
  align-items: center;
  gap: 16px;
}

.user-avatar {
  border: 2px solid #e4e7ed;
}

.avatar-uploader {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.tips-card {
  background: #f0f9ff;
  border: 1px solid #bae6fd;
}

.tips-content {
  color: #606266;
  line-height: 2;
}

.tips-content p {
  margin: 0;
}

:deep(.el-form-item__label) {
  font-weight: 500;
}
</style>
