/**
 * 管理员API服务
 */
import { API_BASE_URL } from './api'

export interface UserListItem {
  id: number
  username: string
  nickname: string | null
  age: number | null
  gender: string | null
}

export interface UserListResponse {
  total: number
  items: UserListItem[]
  page: number
  page_size: number
}

export interface UserDetail {
  id: number
  username: string
  nickname: string | null
  age: number | null
  gender: string | null
  pmh: string | null
  avatar: string | null
  created_at: string
}

export interface UserUpdateData {
  nickname?: string
  age?: number
  gender?: string
  pmh?: string
  avatar?: string
}

export interface PasswordUpdateData {
  new_password: string
  confirm_password: string
}

/**
 * 获取用户列表
 */
export async function getUserList(
  page: number = 1,
  pageSize: number = 8
): Promise<UserListResponse> {
  const token = localStorage.getItem('token')
  const response = await fetch(
    `${API_BASE_URL}/admin/users?page=${page}&page_size=${pageSize}`,
    {
      headers: {
        'X-Token': token || ''
      }
    }
  )

  const data = await response.json()

  if (!response.ok || data.code !== 200) {
    throw new Error(data.message || data.detail || '获取用户列表失败')
  }

  // 返回 data.data 中的实际数据
  return data.data
}

/**
 * 搜索用户
 */
export async function searchUsers(
  keyword: string,
  page: number = 1,
  pageSize: number = 8
): Promise<UserListResponse> {
  const token = localStorage.getItem('token')
  const response = await fetch(
    `${API_BASE_URL}/admin/users/search?keyword=${encodeURIComponent(keyword)}&page=${page}&page_size=${pageSize}`,
    {
      headers: {
        'X-Token': token || ''
      }
    }
  )
  
  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.message || '搜索用户失败')
  }
  
  return response.json()
}

/**
 * 获取用户详情
 */
export async function getUserDetail(userId: number): Promise<UserDetail> {
  const token = localStorage.getItem('token')
  const response = await fetch(
    `${API_BASE_URL}/admin/users/${userId}`,
    {
      headers: {
        'X-Token': token || ''
      }
    }
  )
  
  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.message || '获取用户详情失败')
  }
  
  return response.json()
}

/**
 * 更新用户信息
 */
export async function updateUser(
  userId: number,
  data: UserUpdateData
): Promise<any> {
  const token = localStorage.getItem('token')
  const response = await fetch(
    `${API_BASE_URL}/admin/users/${userId}`,
    {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'X-Token': token || ''
      },
      body: JSON.stringify(data)
    }
  )
  
  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.message || '更新用户信息失败')
  }
  
  return response.json()
}

/**
 * 更新用户密码
 */
export async function updateUserPassword(
  userId: number,
  data: PasswordUpdateData
): Promise<any> {
  const token = localStorage.getItem('token')
  const response = await fetch(
    `${API_BASE_URL}/admin/users/${userId}/password`,
    {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'X-Token': token || ''
      },
      body: JSON.stringify(data)
    }
  )
  
  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.message || '更新密码失败')
  }
  
  return response.json()
}

/**
 * 删除用户
 */
export async function deleteUser(userId: number): Promise<any> {
  const token = localStorage.getItem('token')
  const response = await fetch(
    `${API_BASE_URL}/admin/users/${userId}`,
    {
      method: 'DELETE',
      headers: {
        'X-Token': token || ''
      }
    }
  )
  
  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.message || '删除用户失败')
  }
  
  return response.json()
}
