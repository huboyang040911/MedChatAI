from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.models import get_db
from app.schemas.conversation import ConversationResponse, ConversationDetailResponse
from app.schemas.common import ResponseModel
from app.services.conversation_service import ConversationService
from app.services.message_service import MessageService
from app.api.deps import get_current_user
import json

router = APIRouter(prefix="/conversations", tags=["对话管理"])


@router.post("", response_model=ResponseModel[ConversationResponse])
async def create_conversation(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    创建新对话
    
    创建一个新的对话会话
    """
    conversation = await ConversationService.create_conversation(db, user_id)
    
    return ResponseModel(
        code=200,
        message="创建成功",
        data=ConversationResponse.model_validate(conversation)
    )


@router.get("", response_model=ResponseModel[List[ConversationResponse]])
async def list_conversations(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取对话列表
    
    返回当前用户的所有对话，按更新时间倒序排列
    """
    conversations = await ConversationService.get_conversations(db, user_id)
    
    return ResponseModel(
        code=200,
        message="success",
        data=[ConversationResponse.model_validate(c) for c in conversations]
    )


@router.get("/{conversation_id}", response_model=ResponseModel[ConversationDetailResponse])
async def get_conversation(
    conversation_id: int = Path(..., description="对话ID"),
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取对话详情
    
    返回指定对话的详细信息和所有消息
    """
    conversation = await ConversationService.get_conversation(db, conversation_id, user_id)
    
    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="对话不存在"
        )
    
    # 获取消息
    messages = await MessageService.get_messages(db, conversation_id)
    
    # 构建响应数据
    response_data = {
        "id": conversation.id,
        "title": conversation.title,
        "created_at": conversation.created_at,
        "updated_at": conversation.updated_at,
        "messages": [
            {
                "id": msg.id,
                "role": msg.role,
                "content": msg.content,
                "images": json.loads(msg.images),
                "created_at": msg.created_at
            }
            for msg in messages
        ]
    }
    
    return ResponseModel(
        code=200,
        message="success",
        data=ConversationDetailResponse.model_validate(response_data)
    )


@router.delete("/{conversation_id}", response_model=ResponseModel[None])
async def delete_conversation(
    conversation_id: int = Path(..., description="对话ID"),
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    删除对话
    
    删除指定的对话及其所有消息
    """
    success = await ConversationService.delete_conversation(db, conversation_id, user_id)
    
    if not success:
        raise HTTPException(
            status_code=404,
            detail="对话不存在"
        )
    
    return ResponseModel(
        code=200,
        message="删除成功",
        data=None
    )
