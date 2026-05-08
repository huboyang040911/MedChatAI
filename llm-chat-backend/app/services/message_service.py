from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List, Optional
import json
from app.models.message import Message
from app.models.conversation import Conversation
from app.schemas.message import MessageCreate


class MessageService:
    @staticmethod
    async def create_message(
        db: AsyncSession,
        conversation_id: int,
        role: str,
        content: str,
        images: Optional[List[str]] = None,
        first_token_time: Optional[float] = None
    ) -> Message:
        """创建消息"""
        db_message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            images=json.dumps(images or []),
            first_token_time=first_token_time
        )
        db.add(db_message)
        await db.commit()
        await db.refresh(db_message)
        return db_message
    
    @staticmethod
    async def get_messages(db: AsyncSession, conversation_id: int) -> List[Message]:
        """获取对话的所有消息"""
        result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
        )
        return result.scalars().all()
    
    @staticmethod
    async def get_message_history(db: AsyncSession, conversation_id: int, limit: int = 20) -> List[Message]:
        """获取最近的对话历史（用于 LLM 上下文）"""
        result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(desc(Message.created_at))
            .limit(limit)
        )
        messages = result.scalars().all()
        # 按时间正序返回
        return list(reversed(messages))
