from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)


class UserCreate(UserBase):
    """用户注册"""
    password: str = Field(..., min_length=6, max_length=100)
    nickname: str = Field(..., min_length=1, max_length=50)
    age: int = Field(..., ge=1, le=150)
    gender: str = Field(..., pattern="^(男|女|其他|保密)$")
    pmh: Optional[str] = Field(default=None, max_length=2000)  # 既往病史，可选
    
    @field_validator('pmh', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        """将空字符串转换为 None"""
        if v == '':
            return None
        return v


class UserLogin(UserBase):
    password: str = Field(..., min_length=1)


class UserResponse(BaseModel):
    id: int
    username: str
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    pmh: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class UserProfileUpdate(BaseModel):
    """更新用户信息"""
    nickname: Optional[str] = Field(None, min_length=1, max_length=50)
    age: Optional[int] = Field(None, ge=1, le=150)
    gender: Optional[str] = Field(None, pattern="^(男|女|其他|保密)$")
    pmh: Optional[str] = Field(None, max_length=2000)
    
    @field_validator('pmh', mode='before')
    @classmethod
    def empty_str_to_none(cls, v):
        """将空字符串转换为 None"""
        if v == '':
            return None
        return v


class UserInToken(BaseModel):
    id: int
    username: str


class UserProfileResponse(BaseModel):
    """用户完整信息响应"""
    id: int
    username: str
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    pmh: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True
