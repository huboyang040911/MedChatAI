# LLM 智能对话系统 - 前端

基于 Vue3 + TypeScript + Element Plus 构建的 LLM 对话 Web 应用前端。

## 项目结构

```
llm-chat-frontend/
├── src/
│   ├── services/         # API 服务层
│   │   └── api.ts        # axios 封装和拦截器
│   ├── router/           # 路由配置
│   │   └── index.ts      # 路由定义和导航守卫
│   ├── stores/           # Pinia 状态管理
│   │   ├── user.ts       # 用户状态管理（对接后端认证）
│   │   └── chat.ts       # 对话状态管理（对接后端 API）
│   ├── views/            # 页面视图
│   │   ├── LoginView.vue # 登录页面
│   │   └── ChatView.vue  # 对话页面
│   ├── App.vue           # 根组件
│   └── main.ts           # 入口文件
├── .env                  # 环境变量配置
├── .env.example          # 环境变量示例
├── package.json
└── README.md
```

## 技术栈

- **框架**: Vue 3.5+
- **语言**: TypeScript 5.9+
- **构建工具**: Vite 7.3+
- **UI 组件库**: Element Plus 2.13+
- **状态管理**: Pinia 3.0+
- **路由**: Vue Router 5.0+
- **HTTP 客户端**: Axios 1.7+

## 快速开始

### 安装依赖
```bash
cd llm-chat-frontend
npm install
```

### 配置环境变量
```bash
cp .env.example .env
```

编辑 `.env` 文件：
```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

### 开发模式
```bash
npm run dev
```

### 构建生产版本
```bash
npm run build
```

## 与后端对接说明

### API 服务层 (`src/services/api.ts`)

封装了 axios 实例，包含以下功能：

1. **基础配置**
   - `baseURL`: 从环境变量读取后端 API 地址
   - `timeout`: 30秒超时
   - `Content-Type`: application/json

2. **请求拦截器**
   - 自动从 localStorage 获取 `token`
   - 添加到请求头 `X-Token`

3. **响应拦截器**
   - 解析后端返回格式 `{ code, message, data }`
   - 统一错误处理和提示
   - 401 自动跳转登录页

### 认证机制

使用后端提供的简单 Token 机制：

1. **登录流程**
   ```
   前端发送用户名密码 → 后端验证 → 返回 token → 前端存储到 localStorage
   ```

2. **Token 存储**
   - `localStorage.setItem('token', token)`
   - `localStorage.setItem('user', JSON.stringify(user))`

3. **Token 使用**
   - 每次请求自动携带 `X-Token` Header
   - 路由守卫异步验证 token 有效性

4. **登出流程**
   ```
   调用后端登出接口 → 清除 localStorage → 跳转登录页
   ```

### 接口对接清单

| 功能 | 前端 Store 方法 | 后端接口 | 状态 |
|------|----------------|----------|------|
| 登录 | `userStore.login()` | `POST /auth/login` | ✅ 已对接 |
| 登出 | `userStore.logout()` | `POST /auth/logout` | ✅ 已对接 |
| 获取用户信息 | `userStore.fetchUserInfo()` | `GET /auth/me` | ✅ 已对接 |
| 获取对话列表 | `chatStore.fetchConversations()` | `GET /conversations` | ✅ 已对接 |
| 创建对话 | `chatStore.createConversation()` | `POST /conversations` | ✅ 已对接 |
| 获取对话详情 | `chatStore.fetchConversationDetail()` | `GET /conversations/{id}` | ✅ 已对接 |
| 删除对话 | `chatStore.deleteConversation()` | `DELETE /conversations/{id}` | ✅ 已对接 |
| 发送消息 | `chatStore.sendMessage()` | `POST /conversations/{id}/messages` | ✅ 已对接 |
| 上传图片 | `api.post('/upload/image')` | `POST /upload/image` | ✅ 已对接 |

### 数据格式转换

**时间格式**
- 后端: ISO 8601 字符串 (`2024-01-01T00:00:00`)
- 前端: 使用 `new Date(isoString).getTime()` 转换为时间戳显示

**ID 类型**
- 后端: `number` (自增整数)
- 前端: `number`

**图片 URL**
- 后端返回相对路径: `/uploads/images/xxx.jpg`
- 前端拼接完整 URL: `http://localhost:8000/uploads/images/xxx.jpg`

## 错误处理

API 拦截器统一处理以下错误：

| HTTP 状态码 | 处理方式 |
|------------|----------|
| 401 | 提示登录过期，清除 token，跳转登录页 |
| 403 | 提示无权限 |
| 404 | 提示资源不存在 |
| 500 | 提示服务器错误 |
| 网络错误 | 提示无法连接服务器 |

## 测试账户

- 用户名: `admin`
- 密码: `admin123`

## 注意事项

1. **CORS**: 后端已配置允许跨域，前端无需额外配置
2. **Token 过期**: 后端 Token 有效期 7 天，过期需重新登录
3. **图片上传**: 先上传到后端，获取 URL 后再随消息发送
4. **消息发送**: 发送后会立即收到 AI 回复（非流式）

## 后端服务

确保后端服务运行在 `http://localhost:8000`

后端项目地址: `../llm-chat-backend/`

启动后端:
```bash
cd ../llm-chat-backend
python run.py
```
