from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class DocumentResponse(BaseModel):
    """文档列表中的单条记录"""
    id: int
    file_name: str
    file_size: int
    file_type: str
    status: str           # processing / completed / failed
    chunk_count: int
    error_message: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class DocumentUploadResponse(BaseModel):
    """上传成功响应"""
    id: int
    file_name: str
    status: str
    chunk_count: int

    class Config:
        from_attributes = True