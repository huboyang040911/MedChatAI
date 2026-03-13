# LLM Chat 后端 API

基于 FastAPI + SQLAlchemy + MySQL 构建的 LLM 对话系统后端，集成百度云 OCR 功能。

## 技术栈

- **框架**: FastAPI 0.115+
- **数据库**: MySQL 8.0 + aiomysql
- **ORM**: SQLAlchemy 2.0 (异步)
- **认证**: 自定义 Token 机制（非 JWT）
- **LLM 集成**: Kimi API (Moonshot AI)
- **OCR 集成**: 百度云 OCR API

## 项目结构

```
llm-chat-backend/
├── app/
│   ├── api/              # API 路由
│   │   ├── auth.py       # 认证接口
│   │   ├── conversations.py  # 对话管理
│   │   ├── messages.py   # 消息管理（集成 OCR）
│   │   ├── upload.py     # 文件上传
│   │   └── deps.py       # 依赖注入
│   ├── core/             # 核心配置
│   │   ├── config.py     # 配置管理
│   │   └── security.py   # 安全工具
│   ├── models/           # 数据模型
│   │   ├── __init__.py   # 数据库连接
│   │   ├── user.py       # 用户模型
│   │   ├── conversation.py   # 对话模型
│   │   └── message.py    # 消息模型
│   ├── schemas/          # Pydantic 模型
│   │   ├── user.py
│   │   ├── conversation.py
│   │   ├── message.py
│   │   └── common.py
│   ├── services/         # 业务逻辑
│   │   ├── user_service.py
│   │   ├── conversation_service.py
│   │   ├── message_service.py
│   │   ├── llm_service.py
│   │   └── ocr_service.py    # OCR 服务
│   ├── main.py           # 应用入口
│   └── __init__.py
├── uploads/images/       # 上传图片存储
├── requirements.txt      # 依赖列表
├── .env.example          # 环境变量示例
├── run.py               # 启动脚本
└── API_SPEC.md          # API 规范文档
```

## 快速开始

### 1. 环境准备

- Python 3.9+
- MySQL 8.0+

### 2. 安装依赖

```bash
cd llm-chat-backend
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件，配置数据库、Kimi API 和百度云 OCR
```

### 4. 创建数据库

```sql
CREATE DATABASE llm_chat CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 5. 启动服务

```bash
python run.py
```

服务将启动在 http://localhost:8000

- API 文档: http://localhost:8000/docs
- 健康检查: http://localhost:8000/health

## API 接口概览

### 认证接口
- `POST /api/v1/auth/login` - 用户登录
- `POST /api/v1/auth/logout` - 用户登出
- `GET /api/v1/auth/me` - 获取当前用户信息

### 对话管理
- `POST /api/v1/conversations` - 创建对话
- `GET /api/v1/conversations` - 获取对话列表
- `GET /api/v1/conversations/{id}` - 获取对话详情
- `DELETE /api/v1/conversations/{id}` - 删除对话

### 消息管理
- `POST /api/v1/conversations/{id}/messages` - 发送消息（自动 OCR 识别图片）

### 文件上传
- `POST /api/v1/upload/image` - 上传图片
- `GET /uploads/images/{filename}` - 获取图片

## 认证方式

使用简单的 Token 机制：

1. 登录成功后，服务端返回 `token`
2. 后续请求在 Header 中携带: `X-Token: <token>`
3. Token 有效期 7 天，存储在内存中（生产环境建议使用 Redis）

## 测试账户

- 用户名: `admin`
- 密码: `admin123`

## 配置说明

### 数据库配置
```env
DATABASE_URL=mysql+aiomysql://用户名:密码@主机:端口/数据库名?charset=utf8mb4
```

### Kimi API 配置
从 [Moonshot AI 平台](https://platform.moonshot.cn/) 获取 API Key：

```env
KIMI_API_KEY=your-api-key
KIMI_MODEL=moonshot-v1-8k  # 可选: moonshot-v1-8k/32k/128k
```

如果不配置 API Key，系统将返回模拟回复。

### 百度云 OCR 配置

从 [百度云控制台](https://console.bce.baidu.com/ai/) 获取 API Key：

1. 注册/登录百度云账号
2. 进入「产品服务」→「文字识别」
3. 创建应用，获取 API Key 和 Secret Key
4. 开通「通用文字识别」服务

```env
BAIDU_OCR_API_KEY=your-api-key
BAIDU_OCR_SECRET_KEY=your-secret-key
```

如果不配置 OCR，图片将直接传递给 LLM，不会进行文字识别。

## OCR 功能说明

### 工作原理

1. 用户发送包含图片的消息
2. 系统自动调用百度云 OCR API 识别图片中的文字
3. 将识别结果附加到消息内容中
4. 将完整内容（原消息 + OCR 结果）传递给大模型

### 示例

**用户发送**:
- 文字: "请解释这张图"
- 图片: [包含 "Hello World" 的图片]

**传递给 LLM 的内容**:
```
请解释这张图

[图片文字识别结果]:
Hello World
```

**LLM 回复**: 基于识别出的文字内容生成回复

### 支持的图片格式

- JPG/JPEG
- PNG
- GIF
- WebP

### 识别能力

- 支持中英文混合识别
- 自动检测文字方向
- 支持多行文字识别

## 开发说明

### 添加新接口

1. 在 `app/schemas/` 定义数据模型
2. 在 `app/services/` 实现业务逻辑
3. 在 `app/api/` 添加路由
4. 在 `app/main.py` 注册路由

### 数据库迁移

项目使用 SQLAlchemy 自动建表，如需手动迁移：

```bash
alembic init alembic
alembic revision --autogenerate -m "init"
alembic upgrade head
```

## 注意事项

1. **Token 存储**: 当前使用内存存储，重启服务后所有 Token 失效
2. **图片存储**: 存储在本地 `uploads/images/` 目录
3. **LLM 响应**: 优先实现非流式响应，流式接口已预留
4. **OCR 限制**: 百度云 OCR 有免费额度限制，注意使用量
5. **密码安全**: 使用 SHA256 简单哈希（生产环境建议使用 bcrypt）

## 与前端对接

前端项目需要配置后端 API 地址：

```javascript
// 前端 .env 文件
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

确保前端请求携带 `X-Token` Header。

## 故障排查

### OCR 识别失败

1. 检查 `BAIDU_OCR_API_KEY` 和 `BAIDU_OCR_SECRET_KEY` 是否正确
2. 检查百度云账号是否开通了「通用文字识别」服务
3. 查看后端日志获取详细错误信息

### 图片上传失败

1. 检查 `uploads/images/` 目录是否存在且有写入权限
2. 检查图片大小是否超过 10MB 限制
3. 检查图片格式是否支持
