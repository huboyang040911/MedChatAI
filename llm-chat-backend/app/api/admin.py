"""
管理员API
用于管理员管理用户信息
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.core.security import hash_password

router = APIRouter(prefix="/admin", tags=["admin"])


# ========== Pydantic模型 ==========

class UserListItem(BaseModel):
    """用户列表项"""
    id: int
    username: str
    nickname: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    
    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """用户列表响应"""
    total: int
    items: List[UserListItem]
    page: int
    page_size: int


class UserDetailResponse(BaseModel):
    """用户详情响应"""
    id: int
    username: str
    nickname: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    pmh: Optional[str] = None
    avatar: Optional[str] = None
    created_at: str
    
    class Config:
        from_attributes = True


class UserUpdateRequest(BaseModel):
    """用户更新请求"""
    nickname: Optional[str] = None
    age: Optional[int] = Field(None, ge=0, le=150)
    gender: Optional[str] = None
    pmh: Optional[str] = None
    avatar: Optional[str] = None


class UserPasswordUpdateRequest(BaseModel):
    """用户密码更新请求"""
    new_password: str = Field(..., min_length=6, max_length=50)
    confirm_password: str = Field(..., min_length=6, max_length=50)


class UserUpdateResponse(BaseModel):
    """用户更新响应"""
    id: int
    username: str
    nickname: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    message: str = "更新成功"


# ========== 权限验证 ==========

async def verify_admin(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """验证当前用户是否为管理员"""
    # 获取完整用户对象
    result = await db.execute(select(User).where(User.id == user_id))
    current_user = result.scalar_one_or_none()
    
    if not current_user:
        raise HTTPException(
            status_code=401,
            detail="用户不存在"
        )
    
    if current_user.username != "admin":
        raise HTTPException(
            status_code=403,
            detail="无权限访问，仅管理员可使用此功能"
        )
    return current_user


# ========== API接口 ==========

@router.get("/users")
async def get_user_list(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(8, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(verify_admin)
):
    """
    获取用户列表（分页）
    
    - page: 页码，从1开始
    - page_size: 每页数量，默认8条
    """
    try:
        # 计算偏移量
        offset = (page - 1) * page_size
        
        # 获取总数
        count_result = await db.execute(select(func.count()).select_from(User))
        total = count_result.scalar()
        
        # 获取用户列表
        result = await db.execute(
            select(User)
            .order_by(User.id.desc())
            .offset(offset)
            .limit(page_size)
        )
        users = result.scalars().all()
        
        # 构建响应数据
        items = []
        for user in users:
            items.append({
                "id": user.id,
                "username": user.username,
                "nickname": user.nickname,
                "age": user.age,
                "gender": user.gender
            })
        
        return {
            "code": 200,
            "message": "success",
            "data": {
                "total": total,
                "items": items,
                "page": page,
                "page_size": page_size
            }
        }
    except Exception as e:
        import traceback
        print(f"获取用户列表错误: {e}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"服务器错误: {str(e)}")


@router.get("/users/search", response_model=UserListResponse)
async def search_users(
    keyword: str = Query(..., min_length=1, description="搜索关键词"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(8, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(verify_admin)
):
    """
    按用户名搜索用户
    
    - keyword: 搜索关键词（用户名）
    - page: 页码
    - page_size: 每页数量
    """
    # 计算偏移量
    offset = (page - 1) * page_size
    
    # 构建查询条件
    query = select(User).where(User.username.contains(keyword))
    
    # 获取总数
    count_query = select(func.count()).select_from(User).where(User.username.contains(keyword))
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    # 获取搜索结果
    result = await db.execute(
        query
        .order_by(User.id.desc())
        .offset(offset)
        .limit(page_size)
    )
    users = result.scalars().all()
    
    # 转换为响应模型
    items = [
        UserListItem(
            id=user.id,
            username=user.username,
            nickname=user.nickname,
            age=user.age,
            gender=user.gender
        )
        for user in users
    ]
    
    return UserListResponse(
        total=total,
        items=items,
        page=page,
        page_size=page_size
    )


@router.get("/users/{user_id}", response_model=UserDetailResponse)
async def get_user_detail(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(verify_admin)
):
    """获取用户详情"""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    return UserDetailResponse(
        id=user.id,
        username=user.username,
        nickname=user.nickname,
        age=user.age,
        gender=user.gender,
        pmh=user.pmh,
        avatar=user.avatar,
        created_at=user.created_at.isoformat() if user.created_at else None
    )


@router.put("/users/{user_id}", response_model=UserUpdateResponse)
async def update_user(
    user_id: int,
    update_data: UserUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(verify_admin)
):
    """更新用户信息（不含密码）"""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 更新字段
    if update_data.nickname is not None:
        user.nickname = update_data.nickname
    if update_data.age is not None:
        user.age = update_data.age
    if update_data.gender is not None:
        user.gender = update_data.gender
    if update_data.pmh is not None:
        user.pmh = update_data.pmh
    if update_data.avatar is not None:
        user.avatar = update_data.avatar
    
    await db.commit()
    await db.refresh(user)
    
    return UserUpdateResponse(
        id=user.id,
        username=user.username,
        nickname=user.nickname,
        age=user.age,
        gender=user.gender,
        message="用户信息更新成功"
    )


@router.put("/users/{user_id}/password")
async def update_user_password(
    user_id: int,
    password_data: UserPasswordUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(verify_admin)
):
    """更新用户密码"""
    # 验证两次密码是否一致
    if password_data.new_password != password_data.confirm_password:
        raise HTTPException(status_code=400, detail="两次输入的密码不一致")
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 更新密码（SHA-256哈希）
    user.password_hash = hash_password(password_data.new_password)
    
    await db.commit()
    
    return {
        "id": user.id,
        "username": user.username,
        "message": "密码更新成功"
    }


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(verify_admin)
):
    """删除用户"""
    # 不允许删除管理员自己
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="不能删除管理员账号")
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    
    # 删除用户（级联删除关联的对话）
    await db.delete(user)
    await db.commit()
    
    return {
        "id": user_id,
        "username": user.username,
        "message": "用户删除成功"
    }
