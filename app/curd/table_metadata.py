from sqlalchemy import select, delete, CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.data_sources import DataSource
from app.models.table_metadata import TableMetadata


async def get_table_metadata_list_by_ds_id(db: AsyncSession, ds_id: int):
    base_sql = select(TableMetadata).where(TableMetadata.data_source_id == ds_id)
    result = await db.execute(base_sql)

    return result.scalars().all()


async def get_table_metadata_by_id(db: AsyncSession, id: int):
    base_sql = select(TableMetadata).where(TableMetadata.id == id)
    result = await db.execute(base_sql)

    return result.scalar_one_or_none()


async def create_table_metadata(data: dict, db: AsyncSession):
    obj_orm = TableMetadata(**data)
    db.add(obj_orm)
    await db.commit()
    await db.refresh(obj_orm)

    return obj_orm



async def delete_table_metadata_by_ds_id(ds_id: int, db: AsyncSession):
    base_sql = delete(TableMetadata).where(TableMetadata.data_source_id == ds_id)
    result = await db.execute(base_sql)
    await db.commit()

    return result.rowcount > 0
