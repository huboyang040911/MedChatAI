from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.models import Base


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 用户基本信息
    nickname = Column(String(50), nullable=True)  # 昵称
    avatar = Column(String(255), nullable=True)   # 头像URL
    age = Column(Integer, nullable=True)          # 年龄
    gender = Column(String(10), nullable=True)    # 性别：男/女/其他/保密
    pmh = Column(Text, nullable=True)             # 既往病史(Past Medical History)
    
    # 关系
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
