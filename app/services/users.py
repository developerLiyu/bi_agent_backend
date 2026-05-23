from sqlalchemy.ext.asyncio import AsyncSession

from app.curd import users
from app.schemas.auth import LoginRequest


async def get_user_by_name_with_validate(user_data: LoginRequest, db: AsyncSession):
    """
    获取用户信息
    :param db:
    :param username:
    :param password:
    :return:
    """
    user = await users.get_user_by_name_with_validate(user_data.username, user_data.password, db)
    return user