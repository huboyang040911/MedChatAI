import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict


# 简单的 Token 存储（生产环境应使用 Redis）
token_store: Dict[str, dict] = {}


def generate_token() -> str:
    """生成随机 Token"""
    return secrets.token_urlsafe(32)


def hash_password(password: str) -> str:
    """简单密码哈希（生产环境应使用 bcrypt）"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return hash_password(plain_password) == hashed_password


def create_token(user_id: int, username: str, expire_days: int = 7) -> str:
    """创建用户 Token"""
    token = generate_token()
    expire_at = datetime.utcnow() + timedelta(days=expire_days)
    
    token_store[token] = {
        "user_id": user_id,
        "username": username,
        "created_at": datetime.utcnow(),
        "expire_at": expire_at,
    }
    
    return token


def verify_token(token: str) -> Optional[dict]:
    """验证 Token 是否有效"""
    if token not in token_store:
        return None
    
    token_data = token_store[token]
    if datetime.utcnow() > token_data["expire_at"]:
        # Token 已过期，删除
        del token_store[token]
        return None
    
    return token_data


def delete_token(token: str) -> bool:
    """删除 Token（登出）"""
    if token in token_store:
        del token_store[token]
        return True
    return False


def get_current_user_id(token: str) -> Optional[int]:
    """获取当前用户 ID"""
    token_data = verify_token(token)
    if token_data:
        return token_data["user_id"]
    return None
