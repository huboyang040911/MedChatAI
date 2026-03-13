from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional


class MessageBase(BaseModel):
    content: str = Field(..., min_length=1)
    images: Optional[List[str]] = Field(default=[])


class MessageCreate(MessageBase):
    pass


class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    images: List[str] = []
    created_at: datetime
    
    class Config:
        from_attributes = True


class MessageSendResponse(BaseModel):
    user_message: MessageResponse
    assistant_message: MessageResponse
