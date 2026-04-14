<template>
  <div class="admin-container">
    <!-- 顶部导航栏 -->
    <div class="admin-header">
      <div class="header-left">
        <el-button link @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          返回聊天
        </el-button>
      </div>
      <h1 class="header-title">用户管理</h1>
      <div class="header-right">
        <span class="admin-badge">管理员</span>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="admin-content">
      <!-- 搜索栏 -->
      <div class="search-bar">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索用户名..."
          clearable
          @clear="handleSearchClear"
          @keyup.enter="handleSearch"
        >
          <template #append>
            <el-button @click="handleSearch">
              <el-icon><Search /></el-icon>
            </el-button>
          </template>
        </el-input>
      </div>

      <!-- 用户列表表格 -->
      <el-table :data="userList" v-loading="loading" class="user-table">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="用户名" min-width="120" />
        <el-table-column prop="nickname" label="昵称" min-width="120">
          <template #default="{ row }">
            {{ row.nickname || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="age" label="年龄" width="80">
          <template #default="{ row }">
            {{ row.age || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="gender" label="性别" width="80">
          <template #default="{ row }">
            {{ row.gender || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="密码" width="100">
          <template #default>
            <span class="password-mask">******</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleEdit(row)">
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
            <el-button link type="danger" @click="handleDelete(row)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[8, 16, 24, 32]"
          layout="total, sizes, prev, pager, next"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </div>

    <!-- 编辑用户弹窗 -->
    <el-dialog
      v-model="editDialogVisible"
      title="编辑用户信息"
      width="500px"
      destroy-on-close
    >
      <el-form :model="editForm" label-width="80px">
        <el-form-item label="用户名">
          <el-input v-model="editForm.username" disabled />
        </el-form-item>
        <el-form-item label="昵称">
          <el-input v-model="editForm.nickname" placeholder="请输入昵称" />
        </el-form-item>
        <el-form-item label="年龄">
          <el-input-number v-model="editForm.age" :min="0" :max="150" />
        </el-form-item>
        <el-form-item label="性别">
          <el-select v-model="editForm.gender" placeholder="请选择性别" clearable>
            <el-option label="男" value="男" />
            <el-option label="女" value="女" />
            <el-option label="其他" value="其他" />
            <el-option label="保密" value="保密" />
          </el-select>
        </el-form-item>
        <el-form-item label="既往病史">
          <el-input
            v-model="editForm.pmh"
            type="textarea"
            :rows="3"
            placeholder="请输入既往病史"
          />
        </el-form-item>
        <el-divider>修改密码</el-divider>
        <el-form-item label="新密码">
          <el-input
            v-model="passwordForm.new_password"
            type="password"
            placeholder="请输入新密码"
            show-password
          />
        </el-form-item>
        <el-form-item label="确认密码">
          <el-input
            v-model="passwordForm.confirm_password"
            type="password"
            placeholder="请再次输入新密码"
            show-password
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSave" :loading="saving">
          保存
        </el-button>
      </template>
    </el-dialog>

    <!-- 删除确认对话框 -->
    <el-dialog
      v-model="deleteDialogVisible"
      title="确认删除"
      width="400px"
    >
      <div class="delete-confirm-content">
        <el-icon class="warning-icon"><Warning /></el-icon>
        <p>确定要删除用户 <strong>{{ deleteTarget?.username }}</strong> 吗？</p>
        <p class="warning-text">此操作不可恢复，该用户的所有对话记录也将被删除。</p>
      </div>
      <template #footer>
        <el-button @click="deleteDialogVisible = false">取消</el-button>
        <el-button type="danger" @click="confirmDelete" :loading="deleting">
          确认删除
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowLeft,
  Search,
  Edit,
  Delete,
  Warning,
} from '@element-plus/icons-vue'
import {
  getUserList,
  searchUsers,
  getUserDetail,
  updateUser,
  updateUserPassword,
  deleteUser,
  type UserListItem,
  type UserDetail,
} from '../services/admin'

const router = useRouter()

// 列表数据
const userList = ref<UserListItem[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(8)
const loading = ref(false)

// 搜索
const searchKeyword = ref('')
const isSearching = ref(false)

// 编辑弹窗
const editDialogVisible = ref(false)
const saving = ref(false)
const editForm = ref<Partial<UserDetail>>({})
const passwordForm = ref({
  new_password: '',
  confirm_password: '',
})

// 删除对话框
const deleteDialogVisible = ref(false)
const deleting = ref(false)
const deleteTarget = ref<UserListItem | null>(null)

// 返回聊天页面
const goBack = () => {
  router.push('/chat')
}

// 获取用户列表
const fetchUserList = async () => {
  loading.value = true
  try {
    const res = await getUserList(currentPage.value, pageSize.value)
    userList.value = res.items
    total.value = res.total
  } catch (error: any) {
    ElMessage.error(error.message || '获取用户列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索用户
const handleSearch = async () => {
  if (!searchKeyword.value.trim()) {
    isSearching.value = false
    await fetchUserList()
    return
  }

  loading.value = true
  isSearching.value = true
  try {
    const res = await searchUsers(searchKeyword.value, currentPage.value, pageSize.value)
    userList.value = res.items
    total.value = res.total
  } catch (error: any) {
    ElMessage.error(error.message || '搜索用户失败')
  } finally {
    loading.value = false
  }
}

// 清除搜索
const handleSearchClear = () => {
  searchKeyword.value = ''
  isSearching.value = false
  currentPage.value = 1
  fetchUserList()
}

// 分页大小变化
const handleSizeChange = (val: number) => {
  pageSize.value = val
  currentPage.value = 1
  if (isSearching.value) {
    handleSearch()
  } else {
    fetchUserList()
  }
}

// 页码变化
const handlePageChange = (val: number) => {
  currentPage.value = val
  if (isSearching.value) {
    handleSearch()
  } else {
    fetchUserList()
  }
}

// 编辑用户
const handleEdit = async (row: UserListItem) => {
  try {
    const detail = await getUserDetail(row.id)
    editForm.value = { ...detail }
    passwordForm.value = { new_password: '', confirm_password: '' }
    editDialogVisible.value = true
  } catch (error: any) {
    ElMessage.error(error.message || '获取用户详情失败')
  }
}

// 保存用户
const handleSave = async () => {
  if (!editForm.value.id) return

  saving.value = true
  try {
    // 更新用户信息
    await updateUser(editForm.value.id, {
      nickname: editForm.value.nickname || undefined,
      age: editForm.value.age || undefined,
      gender: editForm.value.gender || undefined,
      pmh: editForm.value.pmh || undefined,
    })

    // 如果有输入密码，更新密码
    if (passwordForm.value.new_password) {
      if (passwordForm.value.new_password !== passwordForm.value.confirm_password) {
        ElMessage.error('两次输入的密码不一致')
        saving.value = false
        return
      }
      await updateUserPassword(editForm.value.id, passwordForm.value)
    }

    ElMessage.success('保存成功')
    editDialogVisible.value = false
    fetchUserList()
  } catch (error: any) {
    ElMessage.error(error.message || '保存失败')
  } finally {
    saving.value = false
  }
}

// 删除用户
const handleDelete = (row: UserListItem) => {
  deleteTarget.value = row
  deleteDialogVisible.value = true
}

// 确认删除
const confirmDelete = async () => {
  if (!deleteTarget.value) return

  deleting.value = true
  try {
    await deleteUser(deleteTarget.value.id)
    ElMessage.success('删除成功')
    deleteDialogVisible.value = false
    fetchUserList()
  } catch (error: any) {
    ElMessage.error(error.message || '删除失败')
  } finally {
    deleting.value = false
  }
}

onMounted(() => {
  fetchUserList()
})
</script>

<style scoped>
.admin-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #f0fdfa 0%, #e0f2fe 100%);
  font-family: 'Figtree', 'Noto Sans SC', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* 顶部导航栏 */
.admin-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 32px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(8, 145, 178, 0.1);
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
}

.admin-badge {
  padding: 6px 14px;
  background: linear-gradient(135deg, #0891b2 0%, #06b6d4 100%);
  color: white;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 600;
}

:deep(.header-left .el-button) {
  color: #64748b;
  font-weight: 500;
}

:deep(.header-left .el-button:hover) {
  color: #0891b2;
}

/* 主内容区 */
.admin-content {
  max-width: 1200px;
  margin: 0 auto;
  padding: 32px 24px;
}

/* 搜索栏 */
.search-bar {
  margin-bottom: 24px;
  max-width: 400px;
}

.search-bar :deep(.el-input__wrapper) {
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(8, 145, 178, 0.06);
}

/* 用户表格 */
.user-table {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 8px 32px rgba(8, 145, 178, 0.08);
}

.user-table :deep(.el-table__header) {
  background: linear-gradient(135deg, rgba(8, 145, 178, 0.06) 0%, rgba(34, 211, 238, 0.04) 100%);
}

.user-table :deep(.el-table__header th) {
  font-weight: 600;
  color: #0f172a;
  background: transparent;
}

.password-mask {
  color: #94a3b8;
  font-family: monospace;
  letter-spacing: 2px;
}

/* 分页 */
.pagination-wrapper {
  margin-top: 24px;
  display: flex;
  justify-content: center;
}

/* 删除确认对话框 */
.delete-confirm-content {
  text-align: center;
  padding: 20px 0;
}

.warning-icon {
  font-size: 48px;
  color: #f59e0b;
  margin-bottom: 16px;
}

.warning-text {
  color: #ef4444;
  font-size: 13px;
  margin-top: 12px;
}

/* 响应式 */
@media (max-width: 768px) {
  .admin-header {
    padding: 12px 16px;
  }

  .header-title {
    font-size: 18px;
  }

  .admin-content {
    padding: 20px 16px;
  }

  .search-bar {
    max-width: 100%;
  }
}
</style>
