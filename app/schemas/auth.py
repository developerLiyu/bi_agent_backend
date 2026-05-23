"""认证相关的 Pydantic 模型"""
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class UserInfo(BaseModel):
    id: int = Field(..., description="用户ID")
    username: str = Field(..., description="用户名，唯一")
    display_name: str = Field(..., description="显示名称")
    role: str = Field(..., description="角色")

    class Config:
        from_attributes = True

class LoginResponse(BaseModel):
    token: str
    user: UserInfo


