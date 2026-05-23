from sqlalchemy import select, delete, CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.data_sources import DataSource


async def get_data_sources_list(db: AsyncSession):
    base_sql = select(DataSource)
    result = await db.execute(base_sql)

    return result.scalars().all()


async def get_data_sources_by_name(db: AsyncSession, name: str):
    base_sql = select(DataSource).where(DataSource.name == name)
    result = await db.execute(base_sql)

    return result.scalar_one_or_none()

async def get_data_sources_by_id(db: AsyncSession, id: int):
    base_sql = select(DataSource).where(DataSource.id == id)
    result = await db.execute(base_sql)

    return result.scalar_one_or_none()


async def create_data_source(data: dict, encrypted_password: str, user_id: int, db: AsyncSession):
    try:
        obj_orm = DataSource(**data)
        obj_orm.encrypted_password = encrypted_password
        obj_orm.created_by = user_id
        db.add(obj_orm)

        await db.commit()
        await db.refresh(obj_orm)

        return obj_orm

    except Exception as e:
        await db.rollback()
        raise


async def get_data_sources_by_name_and_id(db: AsyncSession, name: str, id: int):
    base_sql = select(DataSource).where(DataSource.name == name, DataSource.id != id)
    result = await db.execute(base_sql)

    return result.scalar_one_or_none()



async def update_data_source(id: int, data: dict, encrypted_password: str, db: AsyncSession):
    obj_orm = await get_data_sources_by_id(db, id)
    if not obj_orm:
        return None

    # 有属性，则更新属性（data 已在业务层进行白名单过滤）
    if data:
        for key, value in data.items():
            if hasattr(obj_orm, key):
                setattr(obj_orm, key, value)

    # 如果修改了密码，则更新加密密码
    if encrypted_password:
        obj_orm.encrypted_password = encrypted_password

    try:
        await db.commit()
        await db.refresh(obj_orm)
        return obj_orm
    except Exception as e:
        await db.rollback()
        raise


async def delete_data_source_by_id(id: int, db: AsyncSession):
    base_sql = delete(DataSource).where(DataSource.id == id)
    result = await db.execute(base_sql)
    await db.commit()

    return result.rowcount > 0
