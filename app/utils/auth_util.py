from fastapi import Header, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status
from starlette.requests import Request
from fastapi.security import OAuth2PasswordBearer

from app.curd import users
from app.database import get_db
from app.models.users import User
from app.utils.jwt_util import verify_jwt_token
from app.utils.redis_pool import redis_client

# 基于OAuth2PasswordBearer和jwt校验token
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/system/login", # 指定获取token的接口
    scheme_name="Bearer" # 指定请求头中的认证方式，即请求头格式为Authorization:Bearer + 空格 + token
)


# # ========== 关键修改：自定义token提取依赖 ==========
# async def get_token_from_header(request: Request):
#     """
#     自定义提取token：兼容两种格式
#     1. Authorization: Bearer <token>（标准）
#     2. Authorization: <token>（前端当前格式）
#     """
#     auth_header = request.headers.get("Authorization")
#     if not auth_header:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="请求头缺少Authorization",
#             headers={"WWW-Authenticate": "Bearer"},
#         )
#
#     # 拆分token：兼容有无Bearer前缀
#     parts = auth_header.split()
#     if len(parts) == 1:
#         # 无Bearer前缀，直接取token
#         token = parts[0]
#     elif len(parts) == 2 and parts[0].lower() == "bearer":
#         # 有Bearer前缀，取第二部分
#         token = parts[1]
#     else:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Authorization格式错误（应为Bearer <token> 或直接传token）",
#             headers={"WWW-Authenticate": "Bearer"},
#         )
#     return token



async def get_current_user(
        token: str = Depends(oauth2_scheme), # 格式要求：Authorization: Bearer <token>（标准）
        db: AsyncSession = Depends(get_db)
        ) -> User:
    """
    校验token是否有效  并  返回当前登录用户信息
    :param token
    :return: 当前登录用户信息
    """

    # 第一步：检查 Token是否存在
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的令牌")

    # 第二步：检查 Token 是否在 Redis 黑名单中
    if await redis_client.exists(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token 已失效（已登出）",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 第三步：验证 Token 签名和有效期
    try:
        json_obj = verify_jwt_token(token)

        user = await users.get_user_by_id(json_obj["id"], db)
        return user
    except Exception as e:
        raise e # 因为此处捕获的异常在上一级函数中已给出错误信息，此处不再处理






