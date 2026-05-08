import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import { api } from '@/services/api'

// 后端返回的时间格式是 ISO 字符串，前端需要转换为时间戳
export interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  images?: string[]
  created_at: string  // 后端返回 ISO 格式
  timestamp?: number  // 前端转换后的时间戳（用于显示）
  first_token_time?: number  // 后端返回的首token响应时间（snake_case）
  firstTokenTime?: number  // 前端使用的首token响应时间（camelCase）
  // 智能体搜索相关字段
  sources?: Array<{
    title: string
    link: string
    source: string
    snippet: string
    type?: 'knowledge_base' | 'web_search'  // 来源类型
  }>
  sources_summary?: string
}

export interface Conversation {
  id: number
  title: string
  messages: Message[]
  created_at: string
  updated_at: string
}

// 后端返回的对话列表项（不包含消息）
interface ConversationListItem {
  id: number
  title: string
  created_at: string
  updated_at: string
}

// 发送消息的响应
interface SendMessageResponse {
  user_message: Message
  assistant_message: Message
}

// 流式响应回调
interface StreamCallbacks {
  onStart?: (firstTokenTime: number) => void
  onToken?: (token: string) => void
  onSearchStatus?: (status: SearchStatus) => void  // 搜索状态回调
  onSources?: (sources: SourcesInfo) => void       // 来源信息回调
  onEnd?: () => void
  onError?: (error: string) => void
}

// 搜索状态
interface SearchStatus {
  type: 'search_status'
  status: 'searching' | 'completed' | 'failed'
  message: string
  result_count?: number
}

// 来源信息
interface SourcesInfo {
  type: 'sources'
  has_search: boolean
  sources_summary: string
  sources: Array<{
    title: string
    link: string
    source: string
    snippet: string
  }>
}

export const useChatStore = defineStore('chat', () => {
  // State
  const conversations = ref<Conversation[]>([])
  const currentConversationId = ref<number | null>(null)
  const isLoading = ref(false)
  const streamingContent = ref('')  // 当前流式生成的内容
  const isStreaming = ref(false)     // 是否正在流式生成
  const useProfile = ref(false)      // 是否在回答中参考用户个人信息
  const useAgent = ref(false)        // 是否启用智能体搜索功能

  // Getters
  const currentConversation = computed(() => {
    return conversations.value.find(c => c.id === currentConversationId.value)
  })

  // 辅助函数：将 ISO 时间字符串转换为时间戳
  const parseTime = (isoString: string): number => {
    return new Date(isoString).getTime()
  }

  // 获取对话列表
  const fetchConversations = async (): Promise<void> => {
    try {
      const data = await api.get<ConversationListItem[]>('/conversations')
      // 为每个对话初始化空消息数组
      conversations.value = data.map(conv => ({
        ...conv,
        messages: [],
      }))
    } catch (error) {
      console.error('获取对话列表失败:', error)
    }
  }

  // 创建新对话
  const createConversation = async (): Promise<number | null> => {
    try {
      const conversation = await api.post<ConversationListItem>('/conversations')
      const newConversation: Conversation = {
        ...conversation,
        messages: [],
      }
      conversations.value.unshift(newConversation)
      currentConversationId.value = conversation.id
      return conversation.id
    } catch (error) {
      console.error('创建对话失败:', error)
      return null
    }
  }

  // 获取对话详情（包含消息）
  const fetchConversationDetail = async (conversationId: number): Promise<void> => {
    try {
      const conversation = await api.get<Conversation>(`/conversations/${conversationId}`)
      // 更新本地存储的对话详情
      const index = conversations.value.findIndex(c => c.id === conversationId)
      if (index !== -1) {
        conversations.value[index] = conversation
      } else {
        conversations.value.push(conversation)
      }
    } catch (error) {
      console.error('获取对话详情失败:', error)
    }
  }

  // 选择对话
  const selectConversation = async (id: number): Promise<void> => {
    currentConversationId.value = id
    // 如果该对话没有消息，获取详情
    const conversation = conversations.value.find(c => c.id === id)
    if (!conversation || conversation.messages.length === 0) {
      await fetchConversationDetail(id)
    }
  }

  // 发送消息（非流式 - 保留用于兼容）
  const sendMessage = async (
    conversationId: number,
    content: string,
    images?: string[]
  ): Promise<boolean> => {
    try {
      isLoading.value = true
      
      const response = await api.post<SendMessageResponse>(
        `/conversations/${conversationId}/messages`,
        {
          content,
          images: images || [],
        }
      )
      
      // 更新本地消息列表
      const conversation = conversations.value.find(c => c.id === conversationId)
      if (conversation) {
        conversation.messages.push(response.user_message)
        conversation.messages.push(response.assistant_message)
        conversation.updated_at = new Date().toISOString()
        
        // 如果是第一条消息，更新标题
        if (conversation.messages.length === 2 && content.trim()) {
          conversation.title = content.slice(0, 20) || '新对话'
        }
      }
      
      return true
    } catch (error) {
      console.error('发送消息失败:', error)
      return false
    } finally {
      isLoading.value = false
    }
  }

  // 发送消息（流式）
  const sendMessageStream = async (
    conversationId: number,
    content: string,
    images?: string[],
    callbacks?: StreamCallbacks
  ): Promise<boolean> => {
    return new Promise((resolve, reject) => {
      try {
        isLoading.value = true
        isStreaming.value = true
        streamingContent.value = ''
        
        // 先添加用户消息到本地
        const userMessage: Message = {
          id: Date.now(),
          role: 'user',
          content: content,
          images: images || [],
          created_at: new Date().toISOString(),
        }
        
        const conversation = conversations.value.find(c => c.id === conversationId)
        if (conversation) {
          conversation.messages.push(userMessage)
          conversation.updated_at = new Date().toISOString()
          
          // 如果是第一条消息，更新标题
          if (conversation.messages.length === 1 && content.trim()) {
            conversation.title = content.slice(0, 20) || '新对话'
          }
        }
        
        // 准备 SSE 请求
        const baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
        const token = localStorage.getItem('token')
        
        // 构建请求体
        const requestBody = JSON.stringify({
          content,
          images: images || [],
        })
        
        console.log('【开始流式请求】', `/conversations/${conversationId}/messages/stream`)
        console.log('【使用个人信息】', useProfile.value)
        console.log('【使用智能体搜索】', useAgent.value)
        
        // 使用 fetch API 进行 SSE 请求
        const url = `${baseUrl}/conversations/${conversationId}/messages/stream?use_profile=${useProfile.value}&use_agent=${useAgent.value}`
        fetch(url, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-Token': token || '',
          },
          body: requestBody,
        }).then(response => {
          if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`)
          }
          
          if (!response.body) {
            throw new Error('Response body is null')
          }
          
          const reader = response.body.getReader()
          const decoder = new TextDecoder()
          let firstTokenTime: number | null = null
          let buffer = ''  // 用于存储不完整的数据
          let processedTokens = 0  // 记录已处理的token数量，用于调试
          
          // 读取流数据
          const readStream = async () => {
            try {
              while (true) {
                const { done, value } = await reader.read()
                
                if (done) {
                  console.log('【流式传输完成】')
                  break
                }
                
                // 解码数据
                const chunk = decoder.decode(value, { stream: true })
                buffer += chunk
                
                // SSE 解析：处理 buffer 中所有完整的事件
                while (true) {
                  // 按双换行符分割事件（兼容 \r\n 和 \n）
                  const normalizedBuffer = buffer.replace(/\r\n/g, '\n')
                  const eventEndIndex = normalizedBuffer.indexOf('\n\n')
                  
                  // 如果没有完整的事件，退出循环等待更多数据
                  if (eventEndIndex === -1) {
                    break
                  }
                  
                  // 提取完整事件
                  const eventText = normalizedBuffer.substring(0, eventEndIndex)
                  
                  // 更新 buffer，移除已处理的事件
                  buffer = normalizedBuffer.substring(eventEndIndex + 2)
                  
                  // 解析事件
                  if (!eventText.trim()) continue
                  
                  const lines = eventText.split('\n')
                  let eventType = ''
                  let dataStr = ''
                  
                  for (const line of lines) {
                    const trimmedLine = line.trim()
                    if (trimmedLine.startsWith('event:')) {
                      eventType = trimmedLine.substring(6).trim()
                    } else if (trimmedLine.startsWith('data:')) {
                      dataStr = trimmedLine.substring(5).trim()
                    }
                  }
                  
                  if (!eventType || !dataStr) continue
                  
                  try {
                    const data = JSON.parse(dataStr)
                    
                    switch (eventType) {
                      case 'start':
                        firstTokenTime = data.first_token_time
                        console.log('【首token时间】', firstTokenTime)
                        if (callbacks?.onStart) {
                          callbacks.onStart(firstTokenTime)
                        }
                        break
                        
                      case 'token':
                        processedTokens++
                        // 添加详细的调试日志
                        if (processedTokens <= 5 || processedTokens % 20 === 0) {
                          console.log(`【Token #${processedTokens}】`, JSON.stringify(data.token), '追加前长度:', streamingContent.value.length)
                        }
                        streamingContent.value += data.token
                        if (callbacks?.onToken) {
                          callbacks.onToken(data.token)
                        }
                        break
                      
                      case 'search_status':
                        console.log('【搜索状态】', data)
                        if (callbacks?.onSearchStatus) {
                          callbacks.onSearchStatus(data as SearchStatus)
                        }
                        break
                      
                      case 'sources':
                        console.log('【来源信息】', data)
                        if (callbacks?.onSources) {
                          callbacks.onSources(data as SourcesInfo)
                        }
                        break
                        
                      case 'end':
                        console.log('【结束事件】已处理token数:', processedTokens, '最终内容长度:', streamingContent.value.length)
                        // 添加 AI 回复到消息列表
                        if (conversation) {
                          const assistantMessage: Message = {
                            id: data.message_id || Date.now(),
                            role: 'assistant',
                            content: streamingContent.value,
                            created_at: new Date().toISOString(),
                            firstTokenTime: firstTokenTime || undefined,
                          }
                          conversation.messages.push(assistantMessage)
                        }
                        
                        isStreaming.value = false
                        isLoading.value = false
                        
                        if (callbacks?.onEnd) {
                          callbacks.onEnd()
                        }
                        resolve(true)
                        return
                    }
                  } catch (e) {
                    console.error('解析 SSE 数据失败:', e, '数据:', dataStr)
                  }
                }
              }
              
              // 流结束后，检查 buffer 中是否还有未处理的数据
              if (buffer.trim()) {
                console.log('【流结束后的剩余数据】', JSON.stringify(buffer))
                const normalizedBuffer = buffer.replace(/\r\n/g, '\n')
                const lines = normalizedBuffer.split('\n')
                let eventType = ''
                let dataStr = ''
                
                for (const line of lines) {
                  const trimmedLine = line.trim()
                  if (trimmedLine.startsWith('event:')) {
                    eventType = trimmedLine.substring(6).trim()
                  } else if (trimmedLine.startsWith('data:')) {
                    dataStr = trimmedLine.substring(5).trim()
                  }
                }
                
                if (eventType && dataStr) {
                  try {
                    const data = JSON.parse(dataStr)
                    if (eventType === 'end') {
                      if (conversation) {
                        const assistantMessage: Message = {
                          id: data.message_id || Date.now(),
                          role: 'assistant',
                          content: streamingContent.value,
                          created_at: new Date().toISOString(),
                          firstTokenTime: firstTokenTime || undefined,
                        }
                        conversation.messages.push(assistantMessage)
                      }
                      
                      isStreaming.value = false
                      isLoading.value = false
                      
                      if (callbacks?.onEnd) {
                        callbacks.onEnd()
                      }
                      resolve(true)
                      return
                    }
                  } catch (e) {
                    console.error('解析剩余数据失败:', e)
                  }
                }
              }
              
            } catch (error) {
              console.error('【读取流错误】', error)
              isStreaming.value = false
              isLoading.value = false
              if (callbacks?.onError) {
                callbacks.onError(String(error))
              }
              reject(error)
            }
          }
          
          readStream()
          
        }).catch(error => {
          console.error('【流式请求错误】', error)
          isStreaming.value = false
          isLoading.value = false
          if (callbacks?.onError) {
            callbacks.onError(String(error))
          }
          reject(error)
        })
        
      } catch (error) {
        console.error('【发送流式消息失败】', error)
        isStreaming.value = false
        isLoading.value = false
        if (callbacks?.onError) {
          callbacks.onError(String(error))
        }
        reject(error)
      }
    })
  }

  // 删除对话
  const deleteConversation = async (id: number): Promise<boolean> => {
    try {
      await api.delete(`/conversations/${id}`)
      
      const index = conversations.value.findIndex(c => c.id === id)
      if (index > -1) {
        conversations.value.splice(index, 1)
      }
      
      if (currentConversationId.value === id) {
        currentConversationId.value = conversations.value[0]?.id || null
      }
      
      return true
    } catch (error) {
      console.error('删除对话失败:', error)
      return false
    }
  }

  // 设置加载状态
  const setLoading = (loading: boolean) => {
    isLoading.value = loading
  }

  return {
    conversations,
    currentConversationId,
    currentConversation,
    isLoading,
    isStreaming,
    streamingContent,
    useProfile,
    useAgent,
    fetchConversations,
    createConversation,
    fetchConversationDetail,
    selectConversation,
    sendMessage,
    sendMessageStream,
    deleteConversation,
    setLoading,
  }
})
