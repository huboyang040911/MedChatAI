from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List, Optional
from datetime import datetime
from app.models.conversation import Conversation
from app.models.message import Message
from app.schemas.conversation import ConversationCreate
import json


class ConversationService:
    @staticmethod
    async def create_conversation(db: AsyncSession, user_id: int) -> Conversation:
        """创建新对话"""
        db_conversation = Conversation(
            user_id=user_id,
            title="新对话"
        )
        db.add(db_conversation)
        await db.commit()
        await db.refresh(db_conversation)
        return db_conversation
    
    @staticmethod
    async def get_conversations(db: AsyncSession, user_id: int) -> List[Conversation]:
        """获取用户的所有对话列表"""
        result = await db.execute(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(desc(Conversation.updated_at))
        )
        return result.scalars().all()
    
    @staticmethod
    async def get_conversation(db: AsyncSession, conversation_id: int, user_id: int) -> Optional[Conversation]:
        """获取单个对话详情"""
        result = await db.execute(
            select(Conversation)
            .where(Conversation.id == conversation_id)
            .where(Conversation.user_id == user_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def delete_conversation(db: AsyncSession, conversation_id: int, user_id: int) -> bool:
        """删除对话"""
        conversation = await ConversationService.get_conversation(db, conversation_id, user_id)
        if not conversation:
            return False
        
        await db.delete(conversation)
        await db.commit()
        return True
    
    @staticmethod
    async def update_conversation_title(db: AsyncSession, conversation_id: int, user_id: int, title: str) -> Optional[Conversation]:
        """更新对话标题"""
        conversation = await ConversationService.get_conversation(db, conversation_id, user_id)
        if not conversation:
            return None
        
        conversation.title = title
        conversation.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(conversation)
        return conversation
