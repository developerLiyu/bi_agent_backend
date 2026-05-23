from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.users import User
from app.utils import security
from app.utils.security import get_hash_password


async def get_user_by_id(user_id: int, db: AsyncSession) -> Optional[User]:
    base_sql = select(User).where(User.id == user_id)
    result = await db.execute(base_sql)
    return result.scalar_one_or_none()



async def get_user_by_name_with_validate(username: str, password: str, db: AsyncSession):
    """
    验证用户是否存在
    :param db: 数据库连接对象
    :param username: 用户名
    :param password: 密码
    :return: 用户信息
    """
    user = await get_user_by_username(username, db)

    # password_context = get_hash_password(password)
    # print(password_context)

    if not user:
        # 用户不存在
        return None
    if not security.verify_password(password, user.password_hash):
        # 密码错误
        return None

    # 用户存在
    return user

async def get_user_by_username(username: str, db: AsyncSession):
    """
    根据用户名获取用户信息
    :param db: 数据库连接对象
    :param username: 用户名
    :return: 用户信息
    """
    query = select(User).where(User.username == username)
    result = await db.execute(query)
    return result.scalar_one_or_none()


