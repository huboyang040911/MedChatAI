# LLM Chat 后端 API 规范

## 基础信息

- **基础URL**: `http://localhost:8000/api/v1`
- **认证方式**: Header 中携带 `X-Token`
- **Content-Type**: `application/json`

---

## 认证相关

### 1. 用户登录

**POST** `/auth/login`

**请求体**:
```json
{
  "username": "string",
  "password": "string"
}
```

**响应**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "token": "string",
    "user": {
      "id": 1,
      "username": "admin"
    }
  }
}
```

### 2. 用户登出

**POST** `/auth/logout`

**请求头**:
```
X-Token: <token>
```

**响应**:
```json
{
  "code": 200,
  "message": "success",
  "data": null
}
```

### 3. 获取当前用户信息

**GET** `/auth/me`

**请求头**:
```
X-Token: <token>
```

**响应**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": 1,
    "username": "admin"
  }
}
```

---

## 对话管理

### 1. 创建对话

**POST** `/conversations`

**请求头**:
```
X-Token: <token>
```

**响应**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": 1,
    "title": "新对话",
    "created_at": "2024-01-01T00:00:00",
    "updated_at": "2024-01-01T00:00:00"
  }
}
```

### 2. 获取对话列表

**GET** `/conversations`

**请求头**:
```
X-Token: <token>
```

**响应**:
```json
{
  "code": 200,
  "message": "success",
  "data": [
    {
      "id": 1,
      "title": "对话标题",
      "created_at": "2024-01-01T00:00:00",
      "updated_at": "2024-01-01T00:00:00"
    }
  ]
}
```

### 3. 获取对话详情

**GET** `/conversations/{conversation_id}`

**请求头**:
```
X-Token: <token>
```

**响应**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "id": 1,
    "title": "对话标题",
    "messages": [
      {
        "id": 1,
        "role": "user",
        "content": "你好",
        "images": [],
        "created_at": "2024-01-01T00:00:00"
      },
      {
        "id": 2,
        "role": "assistant",
        "content": "你好！有什么可以帮助你的吗？",
        "images": [],
        "created_at": "2024-01-01T00:00:01"
      }
    ],
    "created_at": "2024-01-01T00:00:00",
    "updated_at": "2024-01-01T00:00:00"
  }
}
```

### 4. 删除对话

**DELETE** `/conversations/{conversation_id}`

**请求头**:
```
X-Token: <token>
```

**响应**:
```json
{
  "code": 200,
  "message": "success",
  "data": null
}
```

---

## 消息管理

### 1. 发送消息

**POST** `/conversations/{conversation_id}/messages`

**请求头**:
```
X-Token: <token>
Content-Type: application/json
```

**请求体**:
```json
{
  "content": "消息内容",
  "images": ["base64_image_data_or_url"]
}
```

**响应**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "user_message": {
      "id": 1,
      "role": "user",
      "content": "消息内容",
      "images": [],
      "created_at": "2024-01-01T00:00:00"
    },
    "assistant_message": {
      "id": 2,
      "role": "assistant",
      "content": "AI回复内容",
      "images": [],
      "created_at": "2024-01-01T00:00:01"
    }
  }
}
```

---

## 图片上传

### 1. 上传图片

**POST** `/upload/image`

**请求头**:
```
X-Token: <token>
Content-Type: multipart/form-data
```

**请求体**:
```
file: <图片文件>
```

**响应**:
```json
{
  "code": 200,
  "message": "success",
  "data": {
    "url": "/uploads/images/xxx.jpg"
  }
}
```

---

## 错误响应格式

```json
{
  "code": 400,
  "message": "错误描述",
  "data": null
}
```

**状态码说明**:
- `200`: 成功
- `400`: 请求参数错误
- `401`: 未认证或认证失败
- `403`: 无权限
- `404`: 资源不存在
- `500`: 服务器内部错误

---

## 数据模型

### User (用户)
```python
{
  "id": int,
  "username": str,
  "password_hash": str,  # 后端存储，不返回
  "created_at": datetime
}
```

### Conversation (对话)
```python
{
  "id": int,
  "user_id": int,
  "title": str,
  "created_at": datetime,
  "updated_at": datetime
}
```

### Message (消息)
```python
{
  "id": int,
  "conversation_id": int,
  "role": str,  # "user" | "assistant"
  "content": str,
  "images": str,  # JSON字符串存储图片URL列表
  "created_at": datetime
}
```
