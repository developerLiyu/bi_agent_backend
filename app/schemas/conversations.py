from pydantic import BaseModel, computed_field
from typing import Optional
from datetime import datetime

class ConversationCreate(BaseModel):
    """创建会话请求"""
    data_source_id: int
    title: Optional[str] = "新对话"

class ConversationResponse(BaseModel):
    """会话响应"""
    id: int
    title: str
    data_source_id: int
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

    # 创建一个状态名称属性，由status获取到，active=进行中, archived=已归档
    @computed_field # 计算属性装饰器
    @property # 属性装饰器
    def status_name(self) -> str:
        if self.status == 'active':
            return '进行中'
        elif self.status == 'archived':
            return '已归档'
        else:
            return '未知'

class MessageResponse(BaseModel):
    """消息响应"""
    id: int
    conversation_id: int
    role: str
    content: str
    msg_type: str
    metadata_json: Optional[dict] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ConversationDetailResponse(BaseModel):
    """会话详情响应（含消息列表）"""
    id: int
    title: str
    data_source_id: int
    status: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageResponse] = []

    class Config:
        from_attributes = True