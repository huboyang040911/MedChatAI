from fastapi import Header, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from app.models import get_db
from app.core.security import verify_token, get_current_user_id


async def get_current_user(
    x_token: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
) -> int:
    """
    获取当前用户 ID 的依赖
    
    从请求头中获取 X-Token，验证并返回用户 ID
    """
    if not x_token:
        raise HTTPException(
            status_code=401,
            detail="未提供认证令牌",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token_data = verify_token(x_token)
    if not token_data:
        raise HTTPException(
            status_code=401,
            detail="认证令牌无效或已过期",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return token_data["user_id"]


async def get_optional_user(
    x_token: Optional[str] = Header(None)
) -> Optional[int]:
    """
    可选的用户认证依赖
    
    用于不需要强制登录的接口
    """
    if not x_token:
        return None
    
    token_data = verify_token(x_token)
    if not token_data:
        return None
    
    return token_data["user_id"]
