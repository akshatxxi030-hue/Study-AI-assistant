from datetime import datetime
from typing import List

from pydantic import BaseModel, ConfigDict, Field


class DocumentUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    filename: str = Field(min_length=1, max_length=150)


class DocumentResponse(BaseModel):
    id: str = Field(validation_alias="_id")
    filename: str
    file_type: str
    size_bytes: int
    status: str     # processing, ready or failed
    chunk_count: int
    created_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    items: List[DocumentResponse]
    total: int
