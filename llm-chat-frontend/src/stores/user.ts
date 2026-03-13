import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import { api } from '@/services/api'

export interface User {
  id: number
  username: string
  nickname?: string
  avatar?: string
  age?: number
  gender?: string
  pmh?: string
  created_at?: string
  updated_at?: string
}

interface LoginResponse {
  token: string
  user: User
}

interface RegisterData {
  username: string
  password: string
  nickname: string
  age: number
  gender: string
  pmh?: string
}

interface RegisterResult {
  success: boolean
  message?: string
}

export const useUserStore = defineStore('user', () => {
  // State
  const user = ref<User | null>(null)
  const token = ref<string | null>(localStorage.getItem('token'))
  const isLoggedIn = computed(() => !!token.value && !!user.value)

  // 从 localStorage 恢复登录状态
  const initFromStorage = async (): Promise<boolean> => {
    const storedToken = localStorage.getItem('token')
    const storedUser = localStorage.getItem('user')
    
    if (storedToken && storedUser) {
      try {
        token.value = storedToken
        user.value = JSON.parse(storedUser)
        
        // 验证 token 是否有效
        const userInfo = await api.get<User>('/auth/me')
        if (userInfo) {
          user.value = userInfo
          return true
        }
      } catch {
        // token 无效，清除存储
        logout()
      }
    }
    return false
  }

  // 登录
  const login = async (username: string, password: string): Promise<boolean> => {
    try {
      const response = await api.post<LoginResponse>('/auth/login', {
        username,
        password,
      })
      
      if (response && response.token) {
        token.value = response.token
        user.value = response.user
        
        // 存储到 localStorage
        localStorage.setItem('token', response.token)
        localStorage.setItem('user', JSON.stringify(response.user))
        
        return true
      }
      return false
    } catch (error: any) {
      // 登录失败，返回 false 而不是抛出异常
      console.error('登录失败:', error)
      return false
    }
  }

  // 注册
  const register = async (data: RegisterData): Promise<RegisterResult> => {
    try {
      const response = await api.post<LoginResponse>('/auth/register', data)
      
      if (response && response.token) {
        token.value = response.token
        user.value = response.user
        
        // 存储到 localStorage
        localStorage.setItem('token', response.token)
        localStorage.setItem('user', JSON.stringify(response.user))
        
        return { success: true }
      }
      return { success: false, message: '注册失败' }
    } catch (error: any) {
      const message = error.response?.data?.message || '注册失败，请检查网络连接'
      return { success: false, message }
    }
  }

  // 登出
  const logout = async (): Promise<void> => {
    try {
      // 调用后端登出接口
      if (token.value) {
        await api.post('/auth/logout')
      }
    } catch {
      // 忽略登出接口的错误
    } finally {
      // 清除状态
      user.value = null
      token.value = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    }
  }

  // 获取当前用户信息
  const fetchUserInfo = async (): Promise<User | null> => {
    try {
      const userInfo = await api.get<User>('/auth/me')
      if (userInfo) {
        user.value = userInfo
        localStorage.setItem('user', JSON.stringify(userInfo))
        return userInfo
      }
      return null
    } catch {
      return null
    }
  }

  // 更新用户信息
  const updateProfile = async (data: Partial<User>): Promise<boolean> => {
    try {
      const updatedUser = await api.put<User>('/auth/me', data)
      if (updatedUser) {
        user.value = { ...user.value, ...updatedUser }
        localStorage.setItem('user', JSON.stringify(user.value))
        return true
      }
      return false
    } catch {
      return false
    }
  }

  // 上传头像
  const uploadAvatar = async (file: File): Promise<string | null> => {
    try {
      const formData = new FormData()
      formData.append('file', file)
      
      const result = await api.post<{ avatar_url: string }>('/auth/avatar', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      })
      
      if (result && result.avatar_url) {
        user.value = { ...user.value, avatar: result.avatar_url }
        localStorage.setItem('user', JSON.stringify(user.value))
        return result.avatar_url
      }
      return null
    } catch {
      return null
    }
  }

  return {
    user,
    token,
    isLoggedIn,
    initFromStorage,
    login,
    register,
    logout,
    fetchUserInfo,
    updateProfile,
    uploadAvatar,
  }
})
