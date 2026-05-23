from fastapi import APIRouter
from fastapi.params import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.users import User
from app.schemas.data_sources import DataSourceCreate, DataSourceUpdate
from app.services import data_sources
from app.utils.auth_util import get_current_user
from app.utils.response import response

router = APIRouter(prefix="/api/data-sources", tags=["数据源管理"])

# 查询数据源列表
@router.get("", description="查询数据源列表")
async def list_data_sources(
        db: AsyncSession = Depends(get_db)
):

    return await data_sources.list_data_sources_service(db)


# 创建数据源
@router.post("", description="创建数据源")
async def create_data_source(
        data: DataSourceCreate,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    if current_user.username != "admin":
        response(code=-1, message="添加失败，权限不足")

    return await data_sources.create_data_source_service(data, db, current_user)


# 修改数据源
@router.put("/{id}", description="修改数据源")
async def update_data_source(
        id: int,
        data: DataSourceUpdate,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    if current_user.username != "admin":
        response(code=-1, message="修改失败，权限不足")

    return await data_sources.update_data_source_service(id, data, db)


# 修改数据源
@router.delete("/{id}", description="删除数据源")
async def delete_data_source(
        id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    if current_user.username != "admin":
        response(code=-1, message="删除失败，权限不足")

    return await data_sources.delete_data_source_service(id, db)

# 测试数据源连通性
@router.post("/{id}/test", description="测试数据源连通性")
async def test_existing_connection(
        id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    if current_user.username != "admin":
        response(code=-1, message="测试失败，权限不足")

    return await data_sources.test_existing_connection_service(id, db)


# 刷新数据源表结构
@router.post("/{id}/refresh-schema", description="刷新数据源表结构")
async def refresh_schema(
        id: int,
        db: AsyncSession = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    if current_user.username != "admin":
        response(code=-1, message="刷新失败，权限不足")

    return await data_sources.refresh_schema_service(id, db)




