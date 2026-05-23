from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class DataSourceCreate(BaseModel):
    """创建数据源请求"""
    name: str = Field(..., min_length=1, max_length=128, description="数据源名称")
    host: str = Field(..., min_length=1, description="数据库主机地址")
    port: int = Field(3306, ge=1, le=65535, description="数据库端口")
    db_name: str = Field(..., min_length=1, description="数据库名称")
    db_user: str = Field(..., min_length=1, description="数据库用户名")
    db_password: str = Field(..., min_length=1, description="数据库密码（明文，后端加密存储）")
    connection_params: Optional[dict] = None
    description: Optional[str] = None

class DataSourceUpdate(BaseModel):
    """编辑数据源请求"""
    name: Optional[str] = Field(None, min_length=1, max_length=128)
    host: Optional[str] = None
    port: Optional[int] = Field(None, ge=1, le=65535)
    db_name: Optional[str] = None
    db_user: Optional[str] = None
    db_password: Optional[str] = None  # 不传则不修改密码
    connection_params: Optional[dict] = None
    description: Optional[str] = None

class DataSourceResponse(BaseModel):
    """数据源响应（不含密码）"""
    id: int
    name: str
    host: str
    port: int
    db_name: str
    db_user: str
    description: Optional[str] = None
    created_by: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class TestConnectionRequest(BaseModel):
    """测试连接请求"""
    host: str
    port: int = 3306
    db_name: str
    db_user: str
    db_password: str

    # class Config:
    #     from_attributes = True

class TestConnectionResponse(BaseModel):
    """测试连接响应"""
    success: bool
    message: str