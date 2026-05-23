from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversations import Conversation
from app.models.knowledge_documents import KnowledgeDocument


async def get_conversations_list_by_user_id(db: AsyncSession, user_id: int):
    base_sql = select(Conversation).where(Conversation.user_id == user_id)
    result = await db.execute(base_sql)

    return result.scalars().all()



async def get_conversations_by_id(db: AsyncSession, id: int):
    base_sql = select(Conversation).where(Conversation.id == id)
    result = await db.execute(base_sql)

    return result.scalar_one_or_none()


async def get_conversations_by_id_and_user_id(db: AsyncSession, conversation_id: int, user_id: int):
    base_sql = select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user_id)
    result = await db.execute(base_sql)

    return result.scalar_one_or_none()


async def create_conversations(data: dict, db: AsyncSession):
    try:
        obj_orm = Conversation(**data)
        db.add(obj_orm)

        await db.commit()
        await db.refresh(obj_orm)

        return obj_orm

    except Exception as e:
        await db.rollback()
        raise





async def update_conversations(id: int, data: dict, db: AsyncSession):
    obj_orm = await get_conversations_by_id(db, id)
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


async def delete_conversations_by_id(id: int, db: AsyncSession):
    base_sql = delete(Conversation).where(Conversation.id == id)
    result = await db.execute(base_sql)
    await db.commit()

    return result.rowcount > 0
