from datetime import datetime
from typing import List

from pydantic import BaseModel, ConfigDict, Field


class ChatCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(default="New chat", min_length=1, max_length=100)


class ChatUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=100)


class ChatResponse(BaseModel):
    id: str = Field(validation_alias="_id")  # MongoDB calls it _id
    title: str
    created_at: datetime
    updated_at: datetime


class ChatListResponse(BaseModel):
    items: List[ChatResponse]
    total: int


class Message(BaseModel):
    role: str       # "user" or "assistant"
    content: str


class ChatHistoryResponse(ChatResponse):
    messages: List[Message]
