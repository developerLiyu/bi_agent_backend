from typing import Union

from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.curd import data_sources, table_metadata
from app.models.users import User
from app.schemas.data_sources import DataSourceResponse, DataSourceCreate, TestConnectionResponse, \
    TestConnectionRequest, DataSourceUpdate
from app.utils import milvus_util
from app.utils.milvus_util import MILVUS_HOST
from app.utils.response import response
from app.utils.security import encrypt_password, decrypt_password


def _format_connection_error(error: str) -> str:
    """将数据库错误转为用户友好的提示"""
    if "timed out" in error.lower() or "timeout" in error.lower():
        return "连接超时，请检查地址和端口是否正确"
    if "Access denied" in error or "1045" in error:
        return "认证失败，请检查用户名和密码"
    if "Unknown database" in error or "1049" in error:
        return f"数据库不存在"
    if "Can't connect" in error or "2003" in error:
        return "无法连接到服务器，请检查地址和端口"
    return f"连接失败: {error[:100]}"


async def _read_all_tables(db: AsyncSession, db_name: str):
    """
        从 INFORMATION_SCHEMA 读取所有表的结构信息

        返回: [
            {
                "table_name": "orders",
                "table_comment": "订单表",
                "columns": [{"name": "id", "type": "bigint", "comment": "主键", "is_primary": True}, ...],
                "row_count": 15000
            },
            ...
        ]
    """
    select_table_sql = text("""
        SELECT
            table_name,
            table_comment,
            table_rows
        FROM INFORMATION_SCHEMA.TABLES
        WHERE table_schema = :db_name AND table_type = 'BASE TABLE' 
        ORDER BY table_name
    """)
    result = await db.execute(select_table_sql, {"db_name": db_name})

    table_metadata_data = []

    for row in result:
        table_name = row[0]
        table_comment = row[1] or ""
        table_rows = row[2] or 0

        # 查询列信息
        select_column_sql = text("""
            SELECT
                column_name,
                column_type,
                column_comment,
                column_key
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE table_schema = :db_name AND table_name = :table_name
            ORDER BY ordinal_position
        """)
        columns_result = await db.execute(select_column_sql, {"db_name": db_name, "table_name": table_name})
        columns = [
            {
                "name": column_name,
                "type": column_type,
                "comment": column_comment,
                "is_primary": column_key == "PRI"
            }
            for column_name, column_type, column_comment, column_key in columns_result
        ]

        table_metadata_data.append(
            {
                "table_name": table_name,
                "table_comment": table_comment,
                "columns": columns,
                "row_count": table_rows
            }
        )

    return table_metadata_data


async def test_connection(data: Union[TestConnectionRequest, DataSourceCreate, DataSourceUpdate]) -> TestConnectionResponse:
    """
    测试数据源连通性
    :param data:
    :return:
    """
    host = data.host
    port = data.port
    db_name = data.db_name
    db_user = data.db_user
    db_password = data.db_password

    connect_url = f"mysql+aiomysql://{db_user}:{db_password}@{host}:{port}/{db_name}?charset=utf8mb4"

    # 创建数据库引擎
    async_engine = create_async_engine(connect_url,
                           echo=True,
                           connect_args={"connect_timeout": 5} # 连接超时5秒
    )

    try:
        async with async_engine.connect() as conn:
            await conn.execute(text("select 1"))

        return TestConnectionResponse(success=True, message="测试数据源连通性成功")

    except Exception as e:
        error_msg = _format_connection_error(str(e))
        return TestConnectionResponse(success=False, message=error_msg)

    finally:
        await async_engine.dispose(close=True)



async def refresh_schema_service(id: int, db: AsyncSession):
    """
    刷新数据源表结构
    （1）校验数据源是否存在
    （2）测试数据源联通性
    （3）从数据源中读取INFORMATION_SCHEMA信息，解析INFORMATION_SCHEMA信息，生成table_metadata记录数据
    （4）整理记录数据信息，用于后面添加milvus记录使用
    （5）删除已有的table_metadata记录数据，添加新的table_metadata记录数据
    （6）删除milvus数据，添加milvus数据
    :param id:
    :param db:
    :return:
    """
    # 查询数据源信息
    obj_orm = await data_sources.get_data_sources_by_id(db, id)
    if not obj_orm:
        return response(code=-1, message="刷新失败，数据源不存在")

    # 数据库连接密码解密
    db_password = decrypt_password(obj_orm.encrypted_password)

    # 读取数据源信息
    request_data = TestConnectionRequest(
        host=obj_orm.host,
        port=obj_orm.port,
        db_name=obj_orm.db_name,
        db_user=obj_orm.db_user,
        db_password=db_password
    )

    test_connect_response: TestConnectionResponse = await test_connection(request_data)

    if not test_connect_response.success:
        return response(code=-2, message="刷新失败，数据源测试连通性失败")

    # 从数据源中读取INFORMATION_SCHEMA信息，解析INFORMATION_SCHEMA信息，生成table_metadata记录数据
    table_metadata_data = await _read_all_tables(db, request_data.db_name)

    # 整理记录数据信息，用于后面添加milvus记录使用
    table_metadata_str_data = []
    for table_metadata_temp in table_metadata_data:
        table_name = table_metadata_temp["table_name"]
        table_comment = table_metadata_temp["table_comment"]
        columns = table_metadata_temp["columns"]
        row_count = table_metadata_temp["row_count"]

        one_table_metadata_str = f"表名：{table_name}"
        one_table_metadata_str += f"\n表注释：{table_comment}"
        one_table_metadata_str += f"\n列信息："
        for column in columns:
            one_table_metadata_str += f"\n  - {column["name"]} ({column["type"]}): {column["comment"]}"
            if column["is_primary"]:
                one_table_metadata_str += " [主键]"

        one_table_metadata_str += f"\n该表总记录行数：约{row_count}行"

        print(one_table_metadata_str)
        table_metadata_str_data.append(one_table_metadata_str)


    # 删除已有的table_metadata记录数据，添加新的table_metadata记录数据
    await table_metadata.delete_table_metadata_by_ds_id(id, db)
    for table_metadata_temp in table_metadata_data:
        await table_metadata.create_table_metadata(
            {
                "data_source_id": id,
                "table_name": table_metadata_temp["table_name"],
                "table_comment": table_metadata_temp["table_comment"],
                "columns_json": table_metadata_temp["columns"],
                "row_count": table_metadata_temp["row_count"]
            },
            db
        )

    # 删除milvus数据，添加milvus数据
    await milvus_util.async_delete_embedding_table(id)
    for one_table_metadata_str in table_metadata_str_data:
        # 获取表信息向量数据
        one_table_metadata_vector = await milvus_util.async_generate_embedding(one_table_metadata_str, "document")

        # 存储表信息向量数据
        await milvus_util.async_insert_embedding_table(id, one_table_metadata_vector)


    return response(code=0, message="刷新成功")


async def list_data_sources_service(db: AsyncSession):
    """
    获取数据源列表
    :param db:
    :return:
    """
    list_orm = await data_sources.get_data_sources_list(db)
    data_list = [DataSourceResponse.model_validate(orm) for orm in list_orm]
    return response(code=0, message="获取数据源列表成功", data=data_list)


async def create_data_source_service(data: DataSourceCreate, db: AsyncSession, current_user: User):
    """
    创建数据源
    :param data:
    :param db:
    :return:
    """
    obj_orm = await data_sources.get_data_sources_by_name(db, data.name)
    if obj_orm:
        return response(code=-2, message="添加失败，已存在数据源")

    # 测试数据源联通性
    test_connect_response = await test_connection(data)
    if not test_connect_response.success:
        return response(code=-3, message="添加失败，数据源测试连通性失败")

    # 添加数据源
    # 获取加密密码
    encrypted_password = encrypt_password(data.db_password)
    obj_orm = await data_sources.create_data_source(
        data.model_dump(mode="json", exclude_unset=True, exclude_none=True, exclude={"db_password"}),
        encrypted_password,
        current_user.id,
        db
    )

    # 添加数据源包含的表的元数据及milvus向量库更新
    await refresh_schema_service(obj_orm.id, db)

    return response(code=0, message="创建数据源成功", data=DataSourceResponse.model_validate(obj_orm))



async def update_data_source_service(id: int, data: DataSourceUpdate, db: AsyncSession):
    """
    修改数据源
    :param id:
    :param data:
    :param db:
    :return:
    """
    existing = await data_sources.get_data_sources_by_id(db, id)
    if not existing:
        return response(code=-1, message="更新失败，数据源不存在")

    if data.name is not None:
        dup = await data_sources.get_data_sources_by_name_and_id(db, data.name, id)
        if dup:
            return response(code=-2, message="更新失败，已存在数据源")

    # 未传密码时使用库中已存密码进行连通性测试；连接参数与提交字段合并
    db_password_plain = (
        data.db_password
        if data.db_password
        else decrypt_password(existing.encrypted_password)
    )
    test_request = TestConnectionRequest(
        host=data.host if data.host is not None else existing.host,
        port=data.port if data.port is not None else existing.port,
        db_name=data.db_name if data.db_name is not None else existing.db_name,
        db_user=data.db_user if data.db_user is not None else existing.db_user,
        db_password=db_password_plain,
    )
    test_connect_response = await test_connection(test_request)
    if not test_connect_response.success:
        return response(
            code=-3,
            message=f"更新失败，{test_connect_response.message}",
        )

    encrypted_password = None
    if data.db_password:
        encrypted_password = encrypt_password(data.db_password)

    update_dict = data.model_dump(
        mode="json",
        exclude_unset=True,
        exclude_none=True,
        exclude={"db_password"},
    )

    try:
        obj_orm = await data_sources.update_data_source(
            id,
            update_dict,
            encrypted_password,
            db,
        )
        if not obj_orm:
            return response(code=-1, message="更新失败，数据源不存在")

        return response(
            code=0,
            message="更新数据源成功",
            data=DataSourceResponse.model_validate(obj_orm),
        )

    except Exception:
        return response(code=-4, message="更新失败，请联系管理员")




async def delete_data_source_service(id: int, db: AsyncSession):
    """
    删除数据源
    :param id:
    :param db:
    :return:
    """
    # 删除milvus数据
    await milvus_util.async_delete_embedding_table(id)

    # 删除table_metadata数据
    await table_metadata.delete_table_metadata_by_ds_id(id, db)

    # 删除数据源数据
    await data_sources.delete_data_source_by_id(id, db)

    return response(code=0, message="删除数据源成功")


async def test_existing_connection_service(id: int, db: AsyncSession):
    """
    测试数据源联通性
    :param id:
    :param db:
    :return:
    """
    # 查询数据源信息
    obj_orm = await data_sources.get_data_sources_by_id(db, id)

    # 数据库连接密码解密
    db_password = decrypt_password(obj_orm.encrypted_password)

    # 读取数据源信息
    request_data = TestConnectionRequest(
        host=obj_orm.host,
        port=obj_orm.port,
        db_name=obj_orm.db_name,
        db_user=obj_orm.db_user,
        db_password=db_password
    )

    test_connect_response: TestConnectionResponse = await test_connection(request_data)

    if test_connect_response.success:
        return response(code=0, message="测试数据源连通性成功")
    else:
        return response(code=-1, message=test_connect_response.message)



















