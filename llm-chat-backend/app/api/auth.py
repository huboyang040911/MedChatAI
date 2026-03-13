from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from app.models import get_db
from app.schemas.user import UserLogin, UserResponse, UserCreate, UserProfileUpdate, UserProfileResponse
from app.schemas.common import ResponseModel
from app.services.user_service import UserService
from app.core.security import delete_token
from app.api.deps import get_current_user
import shutil
from pathlib import Path
from app.core.config import settings

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register", response_model=ResponseModel[dict])
async def register(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    用户注册
    
    - **username**: 用户名（3-50字符）
    - **password**: 密码（6-100字符）
    - **nickname**: 昵称（1-50字符）
    - **age**: 年龄（1-150）
    - **gender**: 性别（男/女/其他/保密）
    - **pmh**: 既往病史（可选，最多2000字符）
    """
    # 先读取原始请求体
    try:
        body = await request.json()
        print(f"【收到注册请求 - 原始数据】")
        print(f"  请求体: {body}")
    except Exception as e:
        print(f"【解析请求体失败】{str(e)}")
        raise HTTPException(status_code=400, detail="请求格式错误")
    
    # 手动验证并创建 UserCreate
    try:
        user_data = UserCreate(**body)
        print(f"【数据验证成功】")
        print(f"  用户名: {user_data.username}")
        print(f"  昵称: {user_data.nickname}")
        print(f"  年龄: {user_data.age}")
        print(f"  性别: {user_data.gender}")
        print(f"  PMH: {user_data.pmh}")
    except Exception as e:
        print(f"【数据验证失败】{str(e)}")
        raise HTTPException(status_code=400, detail=f"数据验证失败: {str(e)}")
    
    # 检查用户名是否已存在
    try:
        existing_user = await UserService.get_user_by_username(db, user_data.username)
        print(f"【检查用户名】查询结果: {existing_user}")
        if existing_user:
            print(f"【用户已存在】直接返回登录信息: {user_data.username}")
            # 用户已存在，直接返回登录信息
            from app.core.security import create_token
            token = create_token(existing_user.id, existing_user.username)
            
            return ResponseModel(
                code=200,
                message="用户已存在，自动登录",
                data={
                    "token": token,
                    "user": {
                        "id": existing_user.id,
                        "username": existing_user.username,
                        "nickname": existing_user.nickname,
                        "age": existing_user.age,
                        "gender": existing_user.gender,
                        "created_at": existing_user.created_at
                    }
                }
            )
    except Exception as e:
        print(f"【检查用户名失败】{str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"检查用户名失败: {str(e)}"
        )
    
    # 创建用户
    try:
        user = await UserService.create_user(db, user_data)
    except Exception as e:
        print(f"【注册失败】创建用户时出错: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"创建用户失败: {str(e)}"
        )
    
    # 生成token
    from app.core.security import create_token
    token = create_token(user.id, user.username)
    
    return ResponseModel(
        code=200,
        message="注册成功",
        data={
            "token": token,
            "user": {
                "id": user.id,
                "username": user.username,
                "nickname": user.nickname,
                "age": user.age,
                "gender": user.gender,
                "created_at": user.created_at
            }
        }
    )


@router.post("/login", response_model=ResponseModel[dict])
async def login(
    login_data: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """
    用户登录
    
    - **username**: 用户名
    - **password**: 密码
    """
    result = await UserService.authenticate(db, login_data)
    
    if not result:
        raise HTTPException(
            status_code=401,
            detail="用户名或密码错误"
        )
    
    user, token = result
    
    return ResponseModel(
        code=200,
        message="登录成功",
        data={
            "token": token,
            "user": {
                "id": user.id,
                "username": user.username,
                "nickname": user.nickname,
                "avatar": user.avatar,
                "age": user.age,
                "gender": user.gender,
                "created_at": user.created_at
            }
        }
    )


@router.post("/logout", response_model=ResponseModel[None])
async def logout(
    x_token: Optional[str] = None
):
    """
    用户登出
    
    需要在请求头中携带 X-Token
    """
    if x_token:
        delete_token(x_token)
    
    return ResponseModel(
        code=200,
        message="登出成功",
        data=None
    )


@router.get("/me", response_model=ResponseModel[UserProfileResponse])
async def get_current_user_info(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取当前登录用户信息
    
    需要在请求头中携带 X-Token
    """
    user = await UserService.get_user_by_id(db, user_id)
    
    if not user:
        raise HTTPException(
            status_code=404,
            detail="用户不存在"
        )
    
    return ResponseModel(
        code=200,
        message="success",
        data=user
    )


@router.put("/me", response_model=ResponseModel[UserProfileResponse])
async def update_user_profile(
    profile_data: UserProfileUpdate,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    更新当前用户信息
    
    - **nickname**: 昵称（可选）
    - **age**: 年龄（可选）
    - **gender**: 性别（可选）
    - **pmh**: 既往病史（可选）
    """
    user = await UserService.update_user_profile(db, user_id, profile_data)
    
    if not user:
        raise HTTPException(
            status_code=404,
            detail="用户不存在"
        )
    
    return ResponseModel(
        code=200,
        message="更新成功",
        data=user
    )


@router.post("/avatar", response_model=ResponseModel[dict])
async def upload_avatar(
    file: UploadFile = File(...),
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    上传用户头像
    
    - 支持格式: jpg, jpeg, png, gif, webp
    - 最大大小: 5MB
    """
    # 检查文件类型
    allowed_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
    file_ext = Path(file.filename).suffix.lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式，请上传: {', '.join(allowed_extensions)}"
        )
    
    # 检查文件大小 (5MB)
    max_size = 5 * 1024 * 1024
    content = await file.read()
    if len(content) > max_size:
        raise HTTPException(
            status_code=400,
            detail="文件大小不能超过5MB"
        )
    
    # 生成文件名
    import uuid
    filename = f"avatar_{user_id}_{uuid.uuid4().hex[:8]}{file_ext}"
    
    # 确保上传目录存在
    upload_dir = Path("uploads/avatars")
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存文件
    file_path = upload_dir / filename
    with open(file_path, "wb") as f:
        f.write(content)
    
    # 更新用户头像URL
    avatar_url = f"/uploads/avatars/{filename}"
    user = await UserService.update_user_avatar(db, user_id, avatar_url)
    
    if not user:
        raise HTTPException(
            status_code=404,
            detail="用户不存在"
        )
    
    return ResponseModel(
        code=200,
        message="头像上传成功",
        data={"avatar_url": avatar_url}
    )
