from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional
from app.schemas.message import MessageResponse


class ConversationBase(BaseModel):
    title: Optional[str] = Field(default="新对话", max_length=200)


class ConversationCreate(ConversationBase):
    pass


class ConversationUpdate(BaseModel):
    title: str = Field(..., max_length=200)


class ConversationResponse(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ConversationDetailResponse(ConversationResponse):
    messages: List[MessageResponse] = []
