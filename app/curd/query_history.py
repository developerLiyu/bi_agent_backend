from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.messages import Message
from app.models.query_history import QueryHistory


async def get_query_history_list_by_conversation_id(db: AsyncSession, conversation_id: int):
    base_sql = (
                select(QueryHistory)
                .where(QueryHistory.conversation_id == conversation_id)
                .order_by(QueryHistory.created_at.asc())
    )
    result = await db.execute(base_sql)

    return result.scalars().all()



async def get_query_history_by_id(db: AsyncSession, id: int):
    base_sql = select(QueryHistory).where(QueryHistory.id == id)
    result = await db.execute(base_sql)

    return result.scalar_one_or_none()



async def create_query_history(data: dict, db: AsyncSession):
    try:
        obj_orm = QueryHistory(**data)
        db.add(obj_orm)

        await db.commit()
        await db.refresh(obj_orm)

        return obj_orm

    except Exception as e:
        await db.rollback()
        raise


async def update_query_history(id: int, data: dict, db: AsyncSession):
    obj_orm = await get_query_history_by_id(db, id)
    if not obj_orm:
        return None

    # 有属性，则更新属性（data 已在业务层进行白名单过滤）
    if data:
        for key, value in data.items():
            if hasattr(obj_orm, key):
                setattr(obj_orm, key, value)

    try:
        await db.commit()
        await db.refresh(obj_orm)
        return obj_orm
    except Exception as e:
        await db.rollback()
        raise


async def delete_query_history_by_id(id: int, db: AsyncSession):
    base_sql = delete(QueryHistory).where(QueryHistory.id == id)
    result = await db.execute(base_sql)
    await db.commit()

    return result.rowcount > 0

async def delete_query_history_by_conversation_id(conversation_id: int, db: AsyncSession):
    base_sql = delete(QueryHistory).where(QueryHistory.conversation_id == conversation_id)
    result = await db.execute(base_sql)
    await db.commit()

    return result.rowcount > 0
