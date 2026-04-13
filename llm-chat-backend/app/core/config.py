from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = "LLM Chat API"
    DEBUG: bool = True
    VERSION: str = "1.0.0"
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = "mysql+aiomysql://root:123456@localhost:3306/llm_chat?charset=utf8mb4"
    
    # 认证配置
    SECRET_KEY: str = "your-secret-key-here-change-in-production"
    TOKEN_EXPIRE_DAYS: int = 7
    
    # Kimi API 配置
    KIMI_API_KEY: Optional[str] = None
    KIMI_API_BASE: str = "https://api.moonshot.cn/v1"
    KIMI_MODEL: str = "moonshot-v1-8k"
    
    # 百度云 OCR 配置
    # 从 https://ai.baidu.com/ai-doc/OCR/zk3h7xz52 获取
    BAIDU_OCR_API_KEY: Optional[str] = None
    BAIDU_OCR_SECRET_KEY: Optional[str] = None
    
    # Dify 知识库配置
    # 从 https://docs.dify.ai/guides/knowledge-base/retrieval 获取
    DIFY_API_KEY: Optional[str] = None
    DIFY_DATASET_ID: Optional[str] = None
    DIFY_API_BASE: str = "https://api.dify.ai/v1"
    
    # SerpAPI 配置（用于智能体搜索）
    # 从 https://serpapi.com/ 获取
    SERPAPI_KEY: Optional[str] = None
    
    # 文件上传配置
    UPLOAD_DIR: str = "uploads/images"
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: set = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
    
    class Config:
        env_file = ".env"


settings = Settings()
