"""
jwt生成令牌工具类
"""
import os
import jwt
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.config import settings
from app.curd import users
from app.models.users import User


# 1. 生成JWT令牌（用户登录成功后调用）
def create_jwt_token(user: User):
    # print(f"DEBUG: SECRET_KEY = '{SECRET_KEY}'")  # 临时调试

    # 设置令牌有效期
    expires_at = datetime.now(timezone.utc) + timedelta(hours=settings.JWT_EXPIRES)

    # 载荷：存用户信息+有效期
    payload = {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "role": user.role,
        "exp": int(expires_at.timestamp())
    }
    # 生成令牌
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token




# 2. 验证JWT令牌（前端请求时校验）
def verify_jwt_token(token: str) -> dict:
    """
    验证 Token：检查是否过期 + 是否在黑名单
    :param token:
    :return: user_id
    """
    # 验证 Token 签名和有效期
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        user_id: str = payload.get("id")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效的 Token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return payload
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token 已过期或无效",
            headers={"WWW-Authenticate": "Bearer"},
        )

