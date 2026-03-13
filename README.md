# 医疗智能对话系统

一个基于大语言模型的医疗领域智能对话系统，支持知识库检索、图片OCR识别、流式响应以及智能体集成等功能。

## 功能特性

### 核心功能
- **智能对话**：基于大语言模型的医疗问答，支持流式响应
- **知识库检索**：集成 Dify 知识库，提供专业医疗知识支持
- **图片OCR**：支持上传图片并识别文字内容
- **用户管理**：完整的用户注册、登录、信息管理功能
- **个人信息参考**：AI可根据用户年龄、性别、既往病史提供个性化建议

### 技术亮点
- **流式响应**：SSE (Server-Sent Events) 实现打字机效果
- **知识库集成**：Dify 知识库检索，提供准确的医疗信息
- **图片识别**：百度OCR API 识别图片中的文字
- **Markdown渲染**：支持代码块、列表、加粗等格式
- **响应式设计**：适配不同屏幕尺寸

## 技术栈

### 后端 (llm-chat-backend)
- **框架**：FastAPI + Python 3.10+
- **数据库**：MySQL + SQLAlchemy (异步)
- **AI模型**：OpenAI GPT-4 / 其他兼容OpenAI API的模型
- **知识库**：Dify API
- **OCR识别**：百度OCR API
- **其他**：Alembic(数据库迁移)、Pydantic(数据验证)

### 前端 (llm-chat-frontend)
- **框架**：Vue 3 + TypeScript
- **构建工具**：Vite
- **UI组件库**：Element Plus
- **状态管理**：Pinia
- **Markdown渲染**：marked
- **HTTP客户端**：Axios

## 项目结构

```
.
├── llm-chat-backend/          # 后端项目
│   ├── app/
│   │   ├── api/              # API路由
│   │   ├── core/             # 核心配置
│   │   ├── models/           # 数据库模型
│   │   ├── schemas/          # Pydantic模型
│   │   ├── services/         # 业务逻辑
│   │   └── main.py           # 应用入口
│   ├── requirements.txt      # Python依赖
│   └── .env.example          # 环境变量示例
│
├── llm-chat-frontend/         # 前端项目
│   ├── src/
│   │   ├── views/            # 页面组件
│   │   ├── stores/           # Pinia状态管理
│   │   ├── services/         # API服务
│   │   └── router/           # 路由配置
│   ├── package.json          # Node依赖
│   └── .env.example          # 环境变量示例
│
└── README.md                 # 项目说明
```

## 快速开始

### 环境要求
- Python 3.10+
- Node.js 18+
- MySQL 8.0+

### 1. 克隆项目

```bash
git clone <your-repo-url>
cd code1
```

### 2. 后端配置

```bash
cd llm-chat-backend

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填写你的API密钥和数据库配置

# 初始化数据库
python init_db.py

# 启动服务
python run.py
```

后端服务将在 http://localhost:8000 启动

### 3. 前端配置

```bash
cd llm-chat-frontend

# 安装依赖
npm install

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件（如有需要）

# 启动开发服务器
npm run dev
```

前端服务将在 http://localhost:5173 启动

### 4. 访问应用

打开浏览器访问 http://localhost:5173

默认测试账号：
- 用户名：`admin`
- 密码：`admin123`

## 配置说明

### 后端环境变量 (.env)

```env
# 数据库配置
DATABASE_URL=mysql+aiomysql://username:password@localhost:3306/llm_chat

# OpenAI API配置
OPENAI_API_KEY=your_openai_api_key
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL=gpt-4

# Dify 知识库配置
DIFY_API_KEY=your_dify_api_key
DIFY_DATASET_ID=your_dataset_id

# 百度OCR配置
BAIDU_OCR_API_KEY=your_baidu_ocr_api_key
BAIDU_OCR_SECRET_KEY=your_baidu_ocr_secret_key

# 其他配置
SECRET_KEY=your_secret_key_for_jwt
```

### 前端环境变量 (.env)

```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

## API文档

启动后端服务后，访问 http://localhost:8000/docs 查看自动生成的 Swagger API 文档。

## 主要功能截图

（此处可添加应用截图）

## 开发计划

- [x] 基础对话功能
- [x] 流式响应
- [x] 知识库检索
- [x] 图片OCR识别
- [x] 用户管理系统
- [x] 个人信息参考
- [ ] 多轮对话上下文优化
- [ ] 语音输入输出
- [ ] 集成智能体联网辅助检索功能

## 贡献指南

1. Fork 本仓库
2. 创建你的特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交你的更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开一个 Pull Request

## 许可证

本项目仅供学习和研究使用。

## 免责声明

本系统提供的医疗建议仅供参考，不能替代专业医师的诊断和治疗。如有身体不适，请及时就医。

## 联系方式

如有问题或建议，欢迎提交 Issue 或联系开发者。

---

**注意**：使用本项目需要配置自己的 API 密钥（OpenAI、Dify、百度OCR等），请确保遵守相关服务条款。
