<template>
  <div class="chat-container">
    <!-- 侧边栏：对话历史 -->
    <aside class="sidebar" :class="{ collapsed: isSidebarCollapsed }">
      <div class="sidebar-header">
        <el-button type="primary" class="new-chat-btn" :icon="Plus" @click="createNewChat">
          {{ isSidebarCollapsed ? '' : '新建对话' }}
        </el-button>
        <el-button
          class="collapse-btn"
          :icon="isSidebarCollapsed ? Expand : Fold"
          circle
          @click="toggleSidebar"
        />
      </div>

      <div class="conversation-list" v-show="!isSidebarCollapsed">
        <div
          v-for="conv in chatStore.conversations"
          :key="conv.id"
          class="conversation-item"
          :class="{ active: conv.id === chatStore.currentConversationId }"
          @click="selectConversation(conv.id)"
        >
          <el-icon class="conv-icon"><ChatLineRound /></el-icon>
          <span class="conv-title">{{ conv.title }}</span>
          <el-button
            class="conv-delete-btn"
            type="danger"
            link
            :icon="Delete"
            @click.stop="handleDeleteConversation(conv.id)"
            title="删除对话"
          />
        </div>

        <el-empty v-if="chatStore.conversations.length === 0" description="暂无对话" :image-size="60" />
      </div>

      <div class="sidebar-footer" v-show="!isSidebarCollapsed">
        <el-dropdown trigger="click" @command="handleUserCommand">
          <div class="user-info">
            <el-avatar
              :size="32"
              :src="userAvatarUrl"
              :icon="UserFilled"
            />
            <span class="username">{{ userStore.user?.username }}</span>
            <el-icon><ArrowDown /></el-icon>
          </div>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="profile" :icon="User">用户信息</el-dropdown-item>
              <el-dropdown-item divided command="logout" :icon="SwitchButton">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </aside>

    <!-- 主聊天区域 -->
    <main class="chat-main">
      <!-- 消息列表 -->
      <div class="message-container" ref="messageContainer">
        <div v-if="!currentConversation" class="welcome-screen">
          <div class="welcome-content">
            <el-icon :size="64" color="#409EFF"><ChatDotRound /></el-icon>
            <h2>开始新的对话</h2>
            <p>点击下方输入框，发送消息开始与 AI 对话</p>
            <el-button type="primary" size="large" @click="createNewChat">
              <el-icon class="el-icon--left"><Plus /></el-icon>
              新建对话
            </el-button>
          </div>
        </div>

        <template v-else>
          <div
            v-for="message in currentConversation.messages"
            :key="message.id"
            class="message-item"
            :class="message.role"
          >
            <div class="message-avatar">
              <el-avatar
                :size="40"
                :src="message.role === 'user' ? userAvatarUrl : ''"
                :icon="message.role === 'user' ? UserFilled : Service"
                :class="message.role"
              />
            </div>
            <div class="message-content">
              <div class="message-bubble">
                <div class="message-text markdown-body" v-html="renderMarkdown(message.content)"></div>
                <div v-if="message.images && message.images.length > 0" class="message-images">
                  <el-image
                    v-for="(img, index) in message.images"
                    :key="index"
                    :src="getImageUrl(img)"
                    :preview-src-list="getImagePreviewList(message.images)"
                    fit="cover"
                    class="message-image"
                  />
                </div>
              </div>
              <div class="message-meta">
                <span class="message-time">{{ formatTime(message.created_at) }}</span>
                <span v-if="message.firstTokenTime" class="first-token-time">
                  ⚡ 首字 {{ message.firstTokenTime.toFixed(2) }}s
                </span>
              </div>
            </div>
          </div>

          <!-- 流式生成中的消息 -->
          <div v-if="chatStore.isStreaming" class="message-item assistant">
            <div class="message-avatar">
              <el-avatar :size="40" :icon="Service" class="assistant" />
            </div>
            <div class="message-content">
              <div class="message-bubble">
                <div class="message-text markdown-body" v-html="renderMarkdown(chatStore.streamingContent)"></div>
                <span class="typing-cursor">|</span>
              </div>
              <div class="message-meta">
                <span v-if="firstTokenTime" class="first-token-time">
                  ⚡ 首字 {{ firstTokenTime.toFixed(2) }}s
                </span>
                <span v-else class="generating-status">
                  <el-icon class="is-loading"><Loading /></el-icon> 生成中...
                </span>
              </div>
            </div>
          </div>

          <!-- 加载状态（非流式时使用） -->
          <div v-else-if="chatStore.isLoading" class="message-item assistant">
            <div class="message-avatar">
              <el-avatar :size="40" :icon="Service" class="assistant" />
            </div>
            <div class="message-content">
              <div class="message-bubble">
                <el-skeleton :rows="2" animated />
              </div>
            </div>
          </div>
        </template>
      </div>

      <!-- 输入区域 -->
      <div class="input-area">
        <div class="input-toolbar">
          <el-tooltip content="上传图片" placement="top">
            <el-button class="toolbar-btn" :icon="Picture" circle @click="triggerImageUpload" />
          </el-tooltip>
          <input
            ref="imageInput"
            type="file"
            accept="image/*"
            multiple
            style="display: none"
            @change="handleImageSelect"
          />
        </div>

        <!-- 已选图片预览 -->
        <div v-if="selectedImages.length > 0" class="image-preview-area">
          <div v-for="(img, index) in selectedImages" :key="index" class="preview-item">
            <el-image :src="img.preview" fit="cover" class="preview-image" />
            <el-icon class="preview-remove" @click="removeImage(index)"><Close /></el-icon>
          </div>
        </div>

        <!-- 使用个人信息开关 -->
        <div class="profile-switch-area">
          <el-switch
            v-model="chatStore.useProfile"
            active-text="参考我的个人信息"
            inactive-text="不参考"
            inline-prompt
          />
          <el-tooltip content="开启后，AI将根据您的年龄、性别、既往病史等信息提供个性化建议" placement="top">
            <el-icon class="info-icon"><InfoFilled /></el-icon>
          </el-tooltip>
        </div>

        <div class="input-box">
          <el-input
            v-model="inputMessage"
            type="textarea"
            :rows="3"
            placeholder="输入消息..."
            resize="none"
            @keydown.enter.prevent="handleSend"
          />
          <el-button
            type="primary"
            class="send-btn"
            :icon="Promotion"
            :disabled="!canSend || chatStore.isStreaming"
            @click="handleSend"
          >
            发送
          </el-button>
        </div>

        <div class="input-tips">
          <el-icon><InfoFilled /></el-icon>
          <span>Enter 发送，Shift + Enter 换行</span>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { marked } from 'marked'
import {
  Plus,
  Fold,
  Expand,
  ChatLineRound,
  Delete,
  UserFilled,
  User,
  ArrowDown,
  SwitchButton,
  ChatDotRound,
  Service,
  Picture,
  Promotion,
  Close,
  InfoFilled,
  Loading,
} from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { useChatStore } from '@/stores/chat'
import { api } from '@/services/api'

// 配置 marked 选项
marked.setOptions({
  breaks: true,  // 支持换行
  gfm: true,     // 支持 GitHub Flavored Markdown
})

const router = useRouter()
const userStore = useUserStore()
const chatStore = useChatStore()

// 侧边栏折叠状态
const isSidebarCollapsed = ref(false)

// 输入相关
const inputMessage = ref('')
const messageContainer = ref<HTMLDivElement>()
const imageInput = ref<HTMLInputElement>()
const selectedImages = ref<{ file: File; preview: string; url?: string }[]>([])

// 流式响应相关
const firstTokenTime = ref<number | null>(null)

// 当前对话
const currentConversation = computed(() => {
  return chatStore.conversations.find((c) => c.id === chatStore.currentConversationId)
})

// 是否可以发送
const canSend = computed(() => {
  return inputMessage.value.trim() || selectedImages.value.length > 0
})

// 用户头像URL
const userAvatarUrl = computed(() => {
  const avatar = userStore.user?.avatar
  if (avatar) {
    // 如果是相对路径，拼接完整URL
    if (avatar.startsWith('/')) {
      return `http://localhost:8000${avatar}`
    }
    return avatar
  }
  return ''
})

// 页面加载时获取对话列表
onMounted(async () => {
  await chatStore.fetchConversations()
})

// 切换侧边栏
const toggleSidebar = () => {
  isSidebarCollapsed.value = !isSidebarCollapsed.value
}

// 创建新对话
const createNewChat = async () => {
  const id = await chatStore.createConversation()
  if (id) {
    inputMessage.value = ''
    selectedImages.value = []
  }
}

// 选择对话
const selectConversation = async (id: number) => {
  await chatStore.selectConversation(id)
  inputMessage.value = ''
  selectedImages.value = []
}

// 处理删除对话
const handleDeleteConversation = async (id: number) => {
  try {
    await ElMessageBox.confirm('确定要删除这个对话吗？此操作不可恢复。', '删除确认', {
      confirmButtonText: '确定删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    const success = await chatStore.deleteConversation(id)
    if (success) {
      ElMessage.success('对话已删除')
    } else {
      ElMessage.error('删除失败')
    }
  } catch (error) {
    // 用户取消删除，不做任何操作
  }
}

// 处理用户操作
const handleUserCommand = async (command: string) => {
  if (command === 'profile') {
    // 跳转到用户信息页面
    router.push('/profile')
  } else if (command === 'logout') {
    await userStore.logout()
    router.push('/login')
    ElMessage.success('已退出登录')
  }
}

// 触发图片上传
const triggerImageUpload = () => {
  imageInput.value?.click()
}

// 处理图片选择
const handleImageSelect = async (event: Event) => {
  const target = event.target as HTMLInputElement
  const files = target.files

  if (!files) return

  for (const file of Array.from(files)) {
    if (!file.type.startsWith('image/')) {
      ElMessage.warning(`${file.name} 不是图片文件`)
      continue
    }

    // 创建预览
    const reader = new FileReader()
    reader.onload = async (e) => {
      if (e.target?.result) {
        selectedImages.value.push({
          file,
          preview: e.target.result as string,
        })
      }
    }
    reader.readAsDataURL(file)
  }

  // 清空 input 以便可以重复选择相同文件
  target.value = ''
}

// 移除图片
const removeImage = (index: number) => {
  selectedImages.value.splice(index, 1)
}

// 上传图片到服务器
const uploadImages = async (): Promise<string[]> => {
  const uploadedUrls: string[] = []

  for (const img of selectedImages.value) {
    if (img.url) {
      // 已经上传过
      uploadedUrls.push(img.url)
      continue
    }

    try {
      const formData = new FormData()
      formData.append('file', img.file)

      const response = await api.post<{ url: string }>('/upload/image', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      })

      if (response && response.url) {
        img.url = response.url
        uploadedUrls.push(response.url)
      }
    } catch (error) {
      ElMessage.error('图片上传失败')
    }
  }

  return uploadedUrls
}

// 发送消息
const handleSend = async () => {
  if (!canSend.value) return

  // 先上传图片
  const imageUrls = await uploadImages()

  const conversationId = chatStore.currentConversationId
  if (!conversationId) {
    // 如果没有选中对话，先创建一个新对话
    const newId = await chatStore.createConversation()
    if (newId) {
      await sendMessageToConversation(newId, imageUrls)
    }
  } else {
    await sendMessageToConversation(conversationId, imageUrls)
  }
}

const sendMessageToConversation = async (conversationId: number, imageUrls: string[]) => {
  const content = inputMessage.value.trim()

  // 清空输入
  inputMessage.value = ''
  selectedImages.value = []
  
  // 重置首字时间
  firstTokenTime.value = null

  // 调用流式 API 发送消息
  try {
    await chatStore.sendMessageStream(
      conversationId,
      content,
      imageUrls,
      {
        onStart: (time) => {
          firstTokenTime.value = time
          scrollToBottom()
        },
        onToken: () => {
          scrollToBottom()
        },
        onEnd: () => {
          // 不重置 firstTokenTime，让它继续显示在已完成的消息中
          scrollToBottom()
        },
        onError: (error) => {
          ElMessage.error('发送消息失败: ' + error)
          firstTokenTime.value = null
        }
      }
    )
  } catch (error) {
    console.error('发送消息失败:', error)
    ElMessage.error('发送消息失败')
  }
}

// 滚动到底部
const scrollToBottom = () => {
  nextTick(() => {
    if (messageContainer.value) {
      messageContainer.value.scrollTop = messageContainer.value.scrollHeight
    }
  })
}

// 监听消息变化，自动滚动
watch(
  () => currentConversation.value?.messages.length,
  () => scrollToBottom(),
)

// 监听流式内容变化，自动滚动
watch(
  () => chatStore.streamingContent,
  () => scrollToBottom(),
)

// 格式化时间
const formatTime = (isoString: string) => {
  const date = new Date(isoString)
  return date.toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
  })
}

// 渲染 Markdown
const renderMarkdown = (content: string) => {
  if (!content) return ''
  return marked.parse(content)
}

// 获取图片完整 URL
const getImageUrl = (url: string) => {
  if (url.startsWith('http')) {
    return url
  }
  // 添加 API 基础 URL
  const baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
  const apiBase = baseUrl.replace('/api/v1', '')
  return `${apiBase}${url}`
}

// 获取图片预览列表
const getImagePreviewList = (images: string[]) => {
  return images.map((img) => getImageUrl(img))
}
</script>

<style scoped>
.chat-container {
  display: flex;
  height: 100vh;
  background: #f5f7fa;
}

/* 侧边栏 */
.sidebar {
  width: 260px;
  background: white;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
  transition: width 0.3s;
}

.sidebar.collapsed {
  width: 60px;
}

.sidebar-header {
  padding: 16px;
  border-bottom: 1px solid #e4e7ed;
  display: flex;
  gap: 8px;
  align-items: center;
}

.new-chat-btn {
  flex: 1;
}

.sidebar.collapsed .new-chat-btn {
  flex: none;
  padding: 8px;
}

.conversation-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.conversation-item {
  display: flex;
  align-items: center;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
  margin-bottom: 4px;
}

.conversation-item:hover {
  background: #f5f7fa;
}

.conversation-item.active {
  background: #ecf5ff;
}

.conv-icon {
  margin-right: 12px;
  color: #909399;
}

.conv-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 14px;
  color: #606266;
}

.conv-delete-btn {
  opacity: 0;
  padding: 4px;
}

.conversation-item:hover .conv-delete-btn {
  opacity: 1;
}

.conv-delete-btn:hover {
  background: #fde2e2;
}

.sidebar-footer {
  padding: 16px;
  border-top: 1px solid #e4e7ed;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  padding: 8px;
  border-radius: 8px;
  transition: background 0.2s;
}

.user-info:hover {
  background: #f5f7fa;
}

.username {
  flex: 1;
  font-size: 14px;
  color: #606266;
}

/* 主聊天区域 */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.message-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.welcome-screen {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.welcome-content {
  text-align: center;
  color: #606266;
}

.welcome-content h2 {
  margin: 24px 0 12px;
  font-size: 24px;
  color: #303133;
}

.welcome-content p {
  margin: 0 0 24px;
  color: #909399;
}

/* 消息样式 */
.message-item {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  animation: fadeIn 0.3s ease;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.message-item.user {
  flex-direction: row-reverse;
}

.message-avatar .el-avatar {
  background: #409eff;
}

.message-avatar .el-avatar.assistant {
  background: #67c23a;
}

.message-content {
  max-width: 70%;
}

.message-item.user .message-content {
  text-align: right;
}

.message-bubble {
  padding: 12px 16px;
  border-radius: 12px;
  background: white;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.message-item.user .message-bubble {
  background: #409eff;
  color: white;
}

.message-text {
  line-height: 1.6;
  word-break: break-word;
}

/* Markdown 渲染样式 */
.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3),
.markdown-body :deep(h4),
.markdown-body :deep(h5),
.markdown-body :deep(h6) {
  margin-top: 16px;
  margin-bottom: 12px;
  font-weight: 600;
  line-height: 1.4;
}

.markdown-body :deep(h1) { font-size: 1.5em; }
.markdown-body :deep(h2) { font-size: 1.3em; }
.markdown-body :deep(h3) { font-size: 1.15em; }
.markdown-body :deep(h4) { font-size: 1.05em; }

.markdown-body :deep(p) {
  margin-top: 0;
  margin-bottom: 12px;
}

.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  margin-top: 0;
  margin-bottom: 12px;
  padding-left: 24px;
}

.markdown-body :deep(li) {
  margin-bottom: 4px;
}

.markdown-body :deep(strong) {
  font-weight: 600;
  color: #303133;
}

.markdown-body :deep(code) {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'Courier New', monospace;
  font-size: 0.9em;
}

.markdown-body :deep(pre) {
  background: #f5f7fa;
  padding: 12px;
  border-radius: 8px;
  overflow-x: auto;
  margin-bottom: 12px;
}

.markdown-body :deep(pre code) {
  background: none;
  padding: 0;
}

.markdown-body :deep(blockquote) {
  margin: 0 0 12px;
  padding: 8px 16px;
  border-left: 4px solid #409eff;
  background: #f5f7fa;
  color: #606266;
}

/* 用户消息的 Markdown 样式调整 */
.message-item.user .markdown-body :deep(strong) {
  color: inherit;
}

.message-item.user .markdown-body :deep(code) {
  background: rgba(255, 255, 255, 0.2);
  color: inherit;
}

.message-item.user .markdown-body :deep(pre) {
  background: rgba(255, 255, 255, 0.15);
}

.message-item.user .markdown-body :deep(blockquote) {
  background: rgba(255, 255, 255, 0.15);
  border-left-color: rgba(255, 255, 255, 0.5);
  color: inherit;
}

/* 打字机光标动画 */
.typing-cursor {
  animation: blink 1s infinite;
}

@keyframes blink {
  0%, 50% { opacity: 1; }
  51%, 100% { opacity: 0; }
}

.message-images {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}

.message-image {
  width: 120px;
  height: 120px;
  border-radius: 8px;
  cursor: pointer;
}

.message-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 4px;
  font-size: 12px;
}

.message-time {
  color: #909399;
}

.message-item.user .message-time {
  color: #c0c4cc;
}

.first-token-time {
  color: #67c23a;
  font-weight: 500;
}

.generating-status {
  color: #909399;
  display: flex;
  align-items: center;
  gap: 4px;
}

/* 输入区域 */
.input-area {
  background: white;
  border-top: 1px solid #e4e7ed;
  padding: 16px 20px;
}

.input-toolbar {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.toolbar-btn {
  color: #606266;
}

.toolbar-btn:hover {
  color: #409eff;
}

.image-preview-area {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

/* 使用个人信息开关区域 */
.profile-switch-area {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  padding: 8px 12px;
  background: #f0f9ff;
  border: 1px solid #bae6fd;
  border-radius: 8px;
}

.profile-switch-area .info-icon {
  color: #409eff;
  cursor: help;
}

.preview-item {
  position: relative;
  width: 80px;
  height: 80px;
}

.preview-image {
  width: 100%;
  height: 100%;
  border-radius: 6px;
}

.preview-remove {
  position: absolute;
  top: -6px;
  right: -6px;
  width: 18px;
  height: 18px;
  background: #f56c6c;
  color: white;
  border-radius: 50%;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
}

.input-box {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

.input-box .el-textarea {
  flex: 1;
}

.send-btn {
  height: fit-content;
  padding: 12px 24px;
}

.input-tips {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

/* 响应式布局 */
@media (max-width: 768px) {
  .sidebar {
    position: fixed;
    left: 0;
    top: 0;
    bottom: 0;
    z-index: 100;
    transform: translateX(-100%);
  }

  .sidebar:not(.collapsed) {
    transform: translateX(0);
  }

  .sidebar.collapsed {
    transform: translateX(-100%);
  }

  .chat-main {
    margin-left: 0;
  }

  .message-content {
    max-width: 85%;
  }

  .message-image {
    width: 100px;
    height: 100px;
  }
}
</style>
