from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin, UserProfileUpdate
from app.core.security import hash_password, verify_password, create_token


class UserService:
    @staticmethod
    async def create_user(db: AsyncSession, user_data: UserCreate) -> User:
        """创建用户（注册）"""
        try:
            print(f"【创建用户】开始创建用户: {user_data.username}")
            # 创建用户
            db_user = User(
                username=user_data.username,
                password_hash=hash_password(user_data.password),
                nickname=user_data.nickname,
                age=user_data.age,
                gender=user_data.gender,
                pmh=user_data.pmh
            )
            db.add(db_user)
            await db.commit()
            await db.refresh(db_user)
            print(f"【创建用户】成功创建用户 ID: {db_user.id}")
            return db_user
        except Exception as e:
            print(f"【创建用户】失败: {str(e)}")
            await db.rollback()
            raise e
    
    @staticmethod
    async def authenticate(db: AsyncSession, login_data: UserLogin) -> Optional[tuple[User, str]]:
        """验证用户并生成 Token"""
        result = await db.execute(
            select(User).where(User.username == login_data.username)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return None
        
        if not verify_password(login_data.password, user.password_hash):
            return None
        
        # 生成 Token
        token = create_token(user.id, user.username)
        return user, token
    
    @staticmethod
    async def get_user_by_id(db: AsyncSession, user_id: int) -> Optional[User]:
        """根据 ID 获取用户"""
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_user_by_username(db: AsyncSession, username: str) -> Optional[User]:
        """根据用户名获取用户"""
        result = await db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def update_user_profile(db: AsyncSession, user_id: int, profile_data: UserProfileUpdate) -> Optional[User]:
        """更新用户信息"""
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        
        if not user:
            return None
        
        # 更新字段
        if profile_data.nickname is not None:
            user.nickname = profile_data.nickname
        if profile_data.age is not None:
            user.age = profile_data.age
        if profile_data.gender is not None:
            user.gender = profile_data.gender
        if profile_data.pmh is not None:
            user.pmh = profile_data.pmh
        
        await db.commit()
        await db.refresh(user)
        return user
    
    @staticmethod
    async def update_user_avatar(db: AsyncSession, user_id: int, avatar_url: str) -> Optional[User]:
        """更新用户头像"""
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        
        if not user:
            return None
        
        user.avatar = avatar_url
        await db.commit()
        await db.refresh(user)
        return user
    
    @staticmethod
    async def init_test_user(db: AsyncSession):
        """初始化测试用户"""
        result = await db.execute(select(User).where(User.username == "admin"))
        if not result.scalar_one_or_none():
            test_user = User(
                username="admin",
                password_hash=hash_password("admin123"),
                nickname="管理员",
                age=30,
                gender="保密"
            )
            db.add(test_user)
            await db.commit()
