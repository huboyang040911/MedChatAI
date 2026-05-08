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
              <!-- 管理员入口 -->
              <el-dropdown-item
                v-if="userStore.user?.username === 'admin'"
                command="admin"
                :icon="Management"
              >
                用户管理
              </el-dropdown-item>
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
                <span v-if="message.firstTokenTime || message.first_token_time" class="first-token-time">
                  ⚡ 首字 {{ (message.firstTokenTime || message.first_token_time).toFixed(2) }}s
                </span>
              </div>
              <!-- 引用来源（卡片式）-->
              <div v-if="message.sources && message.sources.length > 0" class="message-sources-cards">
                <div class="sources-title">
                  <el-icon><Document /></el-icon>
                  <span>参考来源</span>
                  <el-tag size="small" type="info">{{ message.sources.length }}个来源</el-tag>
                </div>
                
                <div class="sources-cards">
                  <div v-for="(source, idx) in message.sources" :key="idx" class="source-card" :class="{ 'knowledge-base': source.type === 'knowledge_base' }">
                    <div class="source-card-header">
                      <el-tag size="small" :type="source.type === 'knowledge_base' ? 'success' : 'primary'">
                        {{ source.type === 'knowledge_base' ? '📚 ' : '' }}{{ source.source }}
                      </el-tag>
                      <span class="source-card-number">#{{ idx + 1 }}</span>
                    </div>
                    
                    <!-- 知识库来源：普通文本 -->
                    <div v-if="source.type === 'knowledge_base'" class="source-card-title knowledge-title">
                      {{ source.title }}
                    </div>
                    <!-- 网络搜索来源：链接 -->
                    <a v-else :href="source.link" target="_blank" rel="noopener noreferrer" class="source-card-title">
                      {{ source.title }}
                    </a>
                    
                    <div class="source-card-snippet">{{ source.snippet }}</div>
                    
                    <!-- 只有网络搜索来源才显示复制链接按钮 -->
                    <div v-if="source.type !== 'knowledge_base'" class="source-card-actions">
                      <el-button size="small" text @click="copySourceLink(source.link)">
                        <el-icon><Link /></el-icon> 复制链接
                      </el-button>
                    </div>
                  </div>
                </div>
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
                <!-- 搜索状态显示 -->
                <span v-if="searchStatus" class="search-status">
                  <el-icon class="is-loading" v-if="searchStatus.status === 'searching'"><Loading /></el-icon>
                  <el-icon class="search-icon" v-else><Search /></el-icon>
                  {{ searchStatus.message }}
                </span>
                <span v-if="firstTokenTime" class="first-token-time">
                  ⚡ 首字 {{ firstTokenTime.toFixed(2) }}s
                </span>
                <span v-else-if="!searchStatus" class="generating-status">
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
        <!-- 已选图片预览 -->
        <div v-if="selectedImages.length > 0" class="image-preview-area">
          <div v-for="(img, index) in selectedImages" :key="index" class="preview-item">
            <el-image :src="img.preview" fit="cover" class="preview-image" />
            <el-icon class="preview-remove" @click="removeImage(index)"><Close /></el-icon>
          </div>
        </div>

        <!-- 输入框区域 -->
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

        <!-- 底部工具栏 -->
        <div class="input-toolbar-row">
          <!-- 左侧功能按钮 -->
          <div class="toolbar-left">
            <!-- 上传图片按钮 -->
            <el-button
              class="toolbar-btn"
              :class="{ 'is-active': selectedImages.length > 0 }"
              @click="triggerImageUpload"
              title="上传图片"
            >
              <el-icon><Picture /></el-icon>
              <span>图片</span>
              <span v-if="selectedImages.length > 0" class="badge">{{ selectedImages.length }}</span>
            </el-button>
            <input
              ref="imageInput"
              type="file"
              accept="image/*"
              multiple
              style="display: none"
              @change="handleImageSelect"
            />

            <!-- 智能体搜索按钮 -->
            <el-button
              class="toolbar-btn"
              :class="{ 'is-active': chatStore.useAgent }"
              @click="chatStore.useAgent = !chatStore.useAgent"
              title="智能体搜索"
            >
              <el-icon><Search /></el-icon>
              <span>智能体</span>
              <el-icon v-if="chatStore.useAgent" class="check-icon"><Check /></el-icon>
            </el-button>

            <!-- 参考个人信息按钮 -->
            <el-button
              class="toolbar-btn"
              :class="{ 'is-active': chatStore.useProfile }"
              @click="chatStore.useProfile = !chatStore.useProfile"
              title="参考个人信息"
            >
              <el-icon><User /></el-icon>
              <span>参考信息</span>
              <el-icon v-if="chatStore.useProfile" class="check-icon"><Check /></el-icon>
            </el-button>
          </div>

          <!-- 右侧提示 -->
          <div class="input-tips">
            <el-icon><InfoFilled /></el-icon>
            <span>Enter 发送，Shift + Enter 换行</span>
          </div>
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
  Search,
  Document,
  Check,
  Management,
  Link,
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

// 智能体搜索状态
interface SearchStatus {
  status: 'searching' | 'completed' | 'failed'
  message: string
}
const searchStatus = ref<SearchStatus | null>(null)

// 当前消息的引用来源
const currentSources = ref<Array<{
  title: string
  link: string
  source: string
  snippet: string
}>>([])
const currentSourcesSummary = ref('')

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
  console.log('用户点击命令:', command)
  console.log('当前用户:', userStore.user)
  
  if (command === 'profile') {
    // 跳转到用户信息页面
    router.push('/profile')
  } else if (command === 'admin') {
    // 跳转到用户管理页面
    console.log('正在跳转到管理员页面...')
    await router.push('/admin/users')
    console.log('跳转完成')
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
  
  // 重置状态
  firstTokenTime.value = null
  searchStatus.value = null
  currentSources.value = []
  currentSourcesSummary.value = ''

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
        onSearchStatus: (status) => {
          searchStatus.value = {
            status: status.status,
            message: status.message
          }
          scrollToBottom()
        },
        onSources: (sourcesInfo) => {
          currentSources.value = sourcesInfo.sources
          currentSourcesSummary.value = sourcesInfo.sources_summary
          scrollToBottom()
        },
        onEnd: () => {
          // 将来源信息和首字耗时附加到最后一条消息
          const messages = currentConversation.value?.messages
          if (messages && messages.length > 0) {
            const lastMessage = messages[messages.length - 1]
            if (lastMessage.role === 'assistant') {
              lastMessage.sources = currentSources.value
              lastMessage.sources_summary = currentSourcesSummary.value
              // 保存首字耗时
              if (firstTokenTime.value) {
                lastMessage.firstTokenTime = firstTokenTime.value
              }
            }
          }
          // 重置搜索状态
          searchStatus.value = null
          scrollToBottom()
        },
        onError: (error) => {
          ElMessage.error('发送消息失败: ' + error)
          firstTokenTime.value = null
          searchStatus.value = null
        }
      }
    )
  } catch (error) {
    console.error('发送消息失败:', error)
    ElMessage.error('发送消息失败')
    searchStatus.value = null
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

// 复制来源链接
const copySourceLink = async (link: string) => {
  try {
    await navigator.clipboard.writeText(link)
    ElMessage.success('链接已复制到剪贴板')
  } catch (error) {
    // 降级方案：使用传统方法复制
    const textArea = document.createElement('textarea')
    textArea.value = link
    textArea.style.position = 'fixed'
    textArea.style.left = '-999999px'
    textArea.style.top = '-999999px'
    document.body.appendChild(textArea)
    textArea.focus()
    textArea.select()
    try {
      document.execCommand('copy')
      ElMessage.success('链接已复制到剪贴板')
    } catch (err) {
      ElMessage.error('复制失败，请手动复制')
    }
    document.body.removeChild(textArea)
  }
}
</script>

<style scoped>
/* ============================================
   医疗智能对话系统 - 专业医疗主题样式
   设计系统: Accessible & Ethical
   主色调: 医疗蓝 #0891B2 | 健康绿 #22C55E
   背景色: #F0FDFA (浅绿) | #FFFFFF (纯白)
   字体: Figtree / Noto Sans
   ============================================ */

@import url('https://fonts.googleapis.com/css2?family=Figtree:wght@300;400;500;600;700&family=Noto+Sans+SC:wght@300;400;500;700&display=swap');

.chat-container {
  display: flex;
  height: 100vh;
  background: linear-gradient(135deg, #f0fdfa 0%, #e0f2fe 100%);
  font-family: 'Figtree', 'Noto Sans SC', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* ============================================
   侧边栏 - 医疗专业风格
   ============================================ */
.sidebar {
  width: 280px;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-right: 1px solid rgba(8, 145, 178, 0.1);
  display: flex;
  flex-direction: column;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 4px 0 24px rgba(8, 145, 178, 0.06);
}

.sidebar.collapsed {
  width: 72px;
}

.sidebar-header {
  padding: 20px 16px;
  border-bottom: 1px solid rgba(8, 145, 178, 0.08);
  display: flex;
  gap: 10px;
  align-items: center;
  background: linear-gradient(180deg, rgba(8, 145, 178, 0.03) 0%, transparent 100%);
}

.new-chat-btn {
  flex: 1;
  background: linear-gradient(135deg, #0891b2 0%, #06b6d4 100%);
  border: none;
  border-radius: 12px;
  padding: 12px 20px;
  font-weight: 500;
  transition: all 0.25s ease;
  box-shadow: 0 4px 14px rgba(8, 145, 178, 0.25);
}

.new-chat-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 20px rgba(8, 145, 178, 0.35);
  background: linear-gradient(135deg, #0e7490 0%, #0891b2 100%);
}

.sidebar.collapsed .new-chat-btn {
  flex: none;
  padding: 12px;
  border-radius: 12px;
}

.collapse-btn {
  border-radius: 10px;
  border: 1px solid rgba(8, 145, 178, 0.15);
  color: #0891b2;
  transition: all 0.2s ease;
}

.collapse-btn:hover {
  background: rgba(8, 145, 178, 0.08);
  border-color: rgba(8, 145, 178, 0.25);
}

.conversation-list {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

/* 自定义滚动条 */
.conversation-list::-webkit-scrollbar {
  width: 6px;
}

.conversation-list::-webkit-scrollbar-track {
  background: transparent;
}

.conversation-list::-webkit-scrollbar-thumb {
  background: rgba(8, 145, 178, 0.2);
  border-radius: 3px;
}

.conversation-list::-webkit-scrollbar-thumb:hover {
  background: rgba(8, 145, 178, 0.35);
}

.conversation-item {
  display: flex;
  align-items: center;
  padding: 14px 12px;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  margin-bottom: 6px;
  border: 1px solid transparent;
}

.conversation-item:hover {
  background: rgba(8, 145, 178, 0.06);
  border-color: rgba(8, 145, 178, 0.1);
  transform: translateX(2px);
}

.conversation-item.active {
  background: linear-gradient(135deg, rgba(8, 145, 178, 0.1) 0%, rgba(34, 211, 238, 0.08) 100%);
  border-color: rgba(8, 145, 178, 0.2);
  box-shadow: 0 2px 8px rgba(8, 145, 178, 0.1);
}

.conv-icon {
  margin-right: 12px;
  color: #0891b2;
  font-size: 18px;
}

.conv-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 14px;
  font-weight: 500;
  color: #334155;
}

.conversation-item.active .conv-title {
  color: #0e7490;
  font-weight: 600;
}

.conv-delete-btn {
  opacity: 0;
  padding: 6px;
  border-radius: 8px;
  transition: all 0.2s ease;
}

.conversation-item:hover .conv-delete-btn {
  opacity: 1;
}

.conv-delete-btn:hover {
  background: rgba(239, 68, 68, 0.1);
  color: #ef4444;
}

.sidebar-footer {
  padding: 16px;
  border-top: 1px solid rgba(8, 145, 178, 0.08);
  background: linear-gradient(0deg, rgba(8, 145, 178, 0.02) 0%, transparent 100%);
}

.user-info {
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  padding: 10px 12px;
  border-radius: 12px;
  transition: all 0.25s ease;
  border: 1px solid transparent;
}

.user-info:hover {
  background: rgba(8, 145, 178, 0.06);
  border-color: rgba(8, 145, 178, 0.12);
}

.username {
  flex: 1;
  font-size: 14px;
  font-weight: 500;
  color: #334155;
}

/* ============================================
   主聊天区域 - 医疗专业风格
   ============================================ */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  position: relative;
}

.message-container {
  flex: 1;
  overflow-y: auto;
  padding: 24px 32px;
  scroll-behavior: smooth;
}

/* 自定义滚动条 */
.message-container::-webkit-scrollbar {
  width: 8px;
}

.message-container::-webkit-scrollbar-track {
  background: transparent;
}

.message-container::-webkit-scrollbar-thumb {
  background: rgba(8, 145, 178, 0.2);
  border-radius: 4px;
}

.message-container::-webkit-scrollbar-thumb:hover {
  background: rgba(8, 145, 178, 0.35);
}

/* ============================================
   欢迎界面 - 医疗主题
   ============================================ */
.welcome-screen {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: radial-gradient(circle at center, rgba(8, 145, 178, 0.05) 0%, transparent 70%);
}

.welcome-content {
  text-align: center;
  padding: 48px;
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(10px);
  border-radius: 24px;
  border: 1px solid rgba(8, 145, 178, 0.1);
  box-shadow: 0 20px 60px rgba(8, 145, 178, 0.12);
  max-width: 480px;
}

.welcome-content .el-icon {
  color: #0891b2;
  filter: drop-shadow(0 4px 12px rgba(8, 145, 178, 0.25));
}

.welcome-content h2 {
  margin: 24px 0 12px;
  font-size: 28px;
  font-weight: 600;
  color: #0f172a;
  letter-spacing: -0.5px;
}

.welcome-content p {
  margin: 0 0 28px;
  color: #64748b;
  font-size: 15px;
  line-height: 1.6;
}

.welcome-content .el-button {
  background: linear-gradient(135deg, #0891b2 0%, #06b6d4 100%);
  border: none;
  border-radius: 12px;
  padding: 14px 32px;
  font-size: 15px;
  font-weight: 500;
  box-shadow: 0 4px 16px rgba(8, 145, 178, 0.3);
  transition: all 0.25s ease;
}

.welcome-content .el-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(8, 145, 178, 0.4);
}

/* ============================================
   消息样式 - 医疗专业配色
   ============================================ */
.message-item {
  display: flex;
  gap: 14px;
  margin-bottom: 24px;
  animation: messageSlideIn 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}

@keyframes messageSlideIn {
  from {
    opacity: 0;
    transform: translateY(16px) scale(0.98);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

.message-item.user {
  flex-direction: row-reverse;
}

/* 头像样式 */
.message-avatar .el-avatar {
  background: linear-gradient(135deg, #0891b2 0%, #06b6d4 100%);
  box-shadow: 0 4px 12px rgba(8, 145, 178, 0.25);
  border: 2px solid white;
}

.message-avatar .el-avatar.assistant {
  background: linear-gradient(135deg, #22c55e 0%, #4ade80 100%);
  box-shadow: 0 4px 12px rgba(34, 197, 94, 0.25);
}

.message-content {
  max-width: 75%;
}

.message-item.user .message-content {
  text-align: right;
}

/* 消息气泡 - 医疗主题 */
.message-bubble {
  padding: 16px 20px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid rgba(8, 145, 178, 0.1);
  box-shadow: 0 4px 16px rgba(8, 145, 178, 0.08), 0 1px 4px rgba(0, 0, 0, 0.04);
  transition: all 0.25s ease;
}

.message-bubble:hover {
  box-shadow: 0 6px 20px rgba(8, 145, 178, 0.12), 0 2px 8px rgba(0, 0, 0, 0.06);
}

/* 用户消息 - 医疗蓝渐变 */
.message-item.user .message-bubble {
  background: linear-gradient(135deg, #0891b2 0%, #06b6d4 100%);
  color: white;
  border: none;
  box-shadow: 0 4px 16px rgba(8, 145, 178, 0.25);
}

.message-item.user .message-bubble:hover {
  box-shadow: 0 6px 20px rgba(8, 145, 178, 0.35);
}

.message-text {
  line-height: 1.7;
  word-break: break-word;
  font-size: 15px;
}

/* ============================================
   Markdown 渲染样式 - 医疗主题
   ============================================ */
.markdown-body :deep(h1),
.markdown-body :deep(h2),
.markdown-body :deep(h3),
.markdown-body :deep(h4),
.markdown-body :deep(h5),
.markdown-body :deep(h6) {
  margin-top: 20px;
  margin-bottom: 14px;
  font-weight: 600;
  line-height: 1.4;
  color: #0f172a;
}

.markdown-body :deep(h1) { font-size: 1.6em; color: #0891b2; }
.markdown-body :deep(h2) { font-size: 1.35em; color: #0e7490; }
.markdown-body :deep(h3) { font-size: 1.2em; }
.markdown-body :deep(h4) { font-size: 1.1em; }

.markdown-body :deep(p) {
  margin-top: 0;
  margin-bottom: 14px;
  line-height: 1.7;
}

.markdown-body :deep(ul),
.markdown-body :deep(ol) {
  margin-top: 0;
  margin-bottom: 14px;
  padding-left: 28px;
}

.markdown-body :deep(li) {
  margin-bottom: 6px;
  line-height: 1.6;
}

.markdown-body :deep(strong) {
  font-weight: 600;
  color: #0f172a;
}

.markdown-body :deep(code) {
  background: rgba(8, 145, 178, 0.08);
  padding: 3px 8px;
  border-radius: 6px;
  font-family: 'JetBrains Mono', 'Fira Code', monospace;
  font-size: 0.9em;
  color: #0891b2;
  border: 1px solid rgba(8, 145, 178, 0.15);
}

.markdown-body :deep(pre) {
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  padding: 16px;
  border-radius: 12px;
  overflow-x: auto;
  margin-bottom: 14px;
  border: 1px solid rgba(8, 145, 178, 0.1);
  box-shadow: inset 0 1px 4px rgba(0, 0, 0, 0.04);
}

.markdown-body :deep(pre code) {
  background: none;
  padding: 0;
  border: none;
  color: #334155;
}

.markdown-body :deep(blockquote) {
  margin: 0 0 14px;
  padding: 12px 20px;
  border-left: 4px solid #0891b2;
  background: linear-gradient(90deg, rgba(8, 145, 178, 0.06) 0%, transparent 100%);
  color: #475569;
  border-radius: 0 8px 8px 0;
  font-style: italic;
}

.markdown-body :deep(a) {
  color: #0891b2;
  text-decoration: none;
  border-bottom: 1px solid rgba(8, 145, 178, 0.3);
  transition: all 0.2s ease;
}

.markdown-body :deep(a:hover) {
  color: #0e7490;
  border-bottom-color: #0891b2;
}

.markdown-body :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 14px;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.markdown-body :deep(th),
.markdown-body :deep(td) {
  padding: 12px 16px;
  text-align: left;
  border-bottom: 1px solid rgba(8, 145, 178, 0.1);
}

.markdown-body :deep(th) {
  background: rgba(8, 145, 178, 0.08);
  font-weight: 600;
  color: #0e7490;
}

.markdown-body :deep(tr:hover) {
  background: rgba(8, 145, 178, 0.03);
}

/* ============================================
   用户消息的 Markdown 样式调整
   ============================================ */
.message-item.user .markdown-body :deep(strong) {
  color: inherit;
  font-weight: 600;
}

.message-item.user .markdown-body :deep(code) {
  background: rgba(255, 255, 255, 0.25);
  color: inherit;
  border-color: rgba(255, 255, 255, 0.3);
}

.message-item.user .markdown-body :deep(pre) {
  background: rgba(255, 255, 255, 0.15);
  border-color: rgba(255, 255, 255, 0.2);
}

.message-item.user .markdown-body :deep(pre code) {
  color: inherit;
}

.message-item.user .markdown-body :deep(blockquote) {
  background: rgba(255, 255, 255, 0.12);
  border-left-color: rgba(255, 255, 255, 0.6);
  color: inherit;
}

.message-item.user .markdown-body :deep(a) {
  color: rgba(255, 255, 255, 0.95);
  border-bottom-color: rgba(255, 255, 255, 0.5);
}

.message-item.user .markdown-body :deep(h1),
.message-item.user .markdown-body :deep(h2) {
  color: rgba(255, 255, 255, 0.95);
}

/* ============================================
   打字机光标动画 - 医疗主题
   ============================================ */
.typing-cursor {
  animation: blink 1s infinite;
  color: #0891b2;
  font-weight: 300;
}

@keyframes blink {
  0%, 50% { opacity: 1; }
  51%, 100% { opacity: 0; }
}

/* ============================================
   消息图片 - 医疗风格
   ============================================ */
.message-images {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 12px;
}

.message-image {
  width: 128px;
  height: 128px;
  border-radius: 12px;
  cursor: pointer;
  border: 2px solid rgba(8, 145, 178, 0.1);
  transition: all 0.25s ease;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.message-image:hover {
  transform: scale(1.03);
  border-color: rgba(8, 145, 178, 0.25);
  box-shadow: 0 4px 16px rgba(8, 145, 178, 0.15);
}

/* ============================================
   消息元信息 - 医疗风格
   ============================================ */
.message-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 6px;
  font-size: 12px;
}

.message-time {
  color: #94a3b8;
  font-weight: 400;
}

.message-item.user .message-time {
  color: rgba(255, 255, 255, 0.7);
}

.first-token-time {
  color: #22c55e;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 4px;
}

.first-token-time::before {
  content: '⚡';
  font-size: 10px;
}

.message-item.user .first-token-time {
  color: rgba(255, 255, 255, 0.85);
}

.generating-status {
  color: #64748b;
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
}

.generating-status .el-icon {
  color: #0891b2;
}

/* ============================================
   搜索状态 - 医疗风格
   ============================================ */
.search-status {
  color: #0891b2;
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
  font-size: 12px;
}

.search-status .search-icon {
  color: #22c55e;
}

/* ============================================
   引用来源 - 卡片式样式
   ============================================ */
.message-sources-cards {
  margin-top: 16px;
  background: linear-gradient(135deg, rgba(8, 145, 178, 0.03) 0%, rgba(34, 211, 238, 0.02) 100%);
  border-radius: 16px;
  border: 1px solid rgba(8, 145, 178, 0.12);
  overflow: hidden;
}

.sources-title {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 14px 16px;
  background: rgba(8, 145, 178, 0.04);
  border-bottom: 1px solid rgba(8, 145, 178, 0.08);
  font-size: 14px;
  font-weight: 600;
  color: #0891b2;
}

.sources-title .el-icon {
  font-size: 16px;
}

.sources-cards {
  padding: 12px;
  display: grid;
  gap: 12px;
}

.source-card {
  background: rgba(255, 255, 255, 0.9);
  border-radius: 12px;
  border: 1px solid rgba(8, 145, 178, 0.1);
  padding: 14px;
  transition: all 0.3s ease;
}

.source-card:hover {
  border-color: rgba(8, 145, 178, 0.2);
  box-shadow: 0 4px 12px rgba(8, 145, 178, 0.08);
  transform: translateY(-2px);
}

.source-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.source-card-number {
  font-size: 12px;
  color: #94a3b8;
  font-weight: 600;
}

.source-card-title {
  display: block;
  font-size: 14px;
  font-weight: 600;
  color: #0f172a;
  text-decoration: none;
  line-height: 1.5;
  margin-bottom: 8px;
  transition: color 0.2s ease;
}

.source-card-title:hover {
  color: #0891b2;
}

.source-card-snippet {
  font-size: 12px;
  color: #64748b;
  line-height: 1.6;
  margin-bottom: 10px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
}

.source-card-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px solid rgba(8, 145, 178, 0.06);
}

.source-card-actions .el-button {
  color: #0891b2;
  font-size: 12px;
}

.source-card-actions .el-button:hover {
  color: #0e7490;
}

/* 知识库来源特殊样式 */
.source-card.knowledge-base {
  background: linear-gradient(135deg, rgba(34, 197, 94, 0.05) 0%, rgba(74, 222, 128, 0.03) 100%);
  border-color: rgba(34, 197, 94, 0.15);
}

.source-card.knowledge-base:hover {
  border-color: rgba(34, 197, 94, 0.25);
  box-shadow: 0 4px 12px rgba(34, 197, 94, 0.1);
}

.source-card-title.knowledge-title {
  color: #166534;
  cursor: default;
}

.source-card-title.knowledge-title:hover {
  color: #166534;
}

/* ============================================
   输入区域 - 医疗专业风格
   ============================================ */
.input-area {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-top: 1px solid rgba(8, 145, 178, 0.1);
  padding: 20px 32px;
  box-shadow: 0 -4px 24px rgba(8, 145, 178, 0.06);
}

/* 底部工具栏 - 水平排列 */
.input-toolbar-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 12px;
  gap: 16px;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.toolbar-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  height: 36px;
  color: #64748b;
  background: rgba(255, 255, 255, 0.8);
  border: 1px solid rgba(8, 145, 178, 0.15);
  border-radius: 10px;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.25s ease;
}

.toolbar-btn:hover {
  color: #0891b2;
  background: rgba(8, 145, 178, 0.08);
  border-color: rgba(8, 145, 178, 0.3);
  transform: translateY(-1px);
}

.toolbar-btn.is-active {
  color: #0891b2;
  background: rgba(8, 145, 178, 0.12);
  border-color: rgba(8, 145, 178, 0.4);
}

.toolbar-btn .badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  background: linear-gradient(135deg, #0891b2 0%, #06b6d4 100%);
  color: white;
  border-radius: 9px;
  font-size: 11px;
  font-weight: 600;
  margin-left: 2px;
}

.toolbar-btn .check-icon {
  color: #22c55e;
  font-size: 14px;
  margin-left: 2px;
}

.image-preview-area {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 14px;
  padding: 14px;
  background: rgba(8, 145, 178, 0.04);
  border-radius: 12px;
  border: 1px solid rgba(8, 145, 178, 0.08);
}

.preview-item {
  position: relative;
  width: 88px;
  height: 88px;
  border-radius: 10px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.preview-image {
  width: 100%;
  height: 100%;
  border-radius: 10px;
  transition: transform 0.25s ease;
}

.preview-item:hover .preview-image {
  transform: scale(1.05);
}

.preview-remove {
  position: absolute;
  top: -4px;
  right: -4px;
  width: 20px;
  height: 20px;
  background: linear-gradient(135deg, #ef4444 0%, #f87171 100%);
  color: white;
  border-radius: 50%;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  box-shadow: 0 2px 6px rgba(239, 68, 68, 0.3);
  transition: all 0.2s ease;
}

.preview-remove:hover {
  transform: scale(1.1);
  box-shadow: 0 3px 8px rgba(239, 68, 68, 0.4);
}

.input-box {
  display: flex;
  gap: 14px;
  align-items: flex-end;
}

.input-box .el-textarea {
  flex: 1;
}

/* 输入框样式优化 */
:deep(.input-box .el-textarea__inner) {
  border-radius: 16px;
  border: 1px solid rgba(8, 145, 178, 0.15);
  background: rgba(255, 255, 255, 0.9);
  padding: 16px 20px;
  font-size: 15px;
  line-height: 1.6;
  transition: all 0.25s ease;
  box-shadow: 0 2px 8px rgba(8, 145, 178, 0.04);
}

:deep(.input-box .el-textarea__inner:focus) {
  border-color: rgba(8, 145, 178, 0.4);
  box-shadow: 0 4px 16px rgba(8, 145, 178, 0.12);
  background: white;
}

:deep(.input-box .el-textarea__inner::placeholder) {
  color: #94a3b8;
}

.send-btn {
  height: fit-content;
  padding: 14px 28px;
  background: linear-gradient(135deg, #0891b2 0%, #06b6d4 100%);
  border: none;
  border-radius: 14px;
  font-weight: 500;
  font-size: 15px;
  box-shadow: 0 4px 16px rgba(8, 145, 178, 0.25);
  transition: all 0.25s ease;
}

.send-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(8, 145, 178, 0.35);
  background: linear-gradient(135deg, #0e7490 0%, #0891b2 100%);
}

.send-btn:disabled {
  background: linear-gradient(135deg, #94a3b8 0%, #cbd5e1 100%);
  box-shadow: none;
  cursor: not-allowed;
}

.input-tips {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #94a3b8;
  white-space: nowrap;
}

.input-tips .el-icon {
  color: #0891b2;
  font-size: 14px;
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

  /* 移动端工具栏适配 */
  .input-toolbar-row {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }

  .toolbar-left {
    width: 100%;
    justify-content: flex-start;
  }

  .toolbar-btn {
    padding: 6px 10px;
    font-size: 12px;
    height: 32px;
  }

  .input-tips {
    font-size: 11px;
  }
}
</style>
