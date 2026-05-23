import time
from fastapi.params import Depends
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.config import settings
from app.utils.security import decrypt_password

from app.curd import data_sources
from app.database import get_db

# 查询超时时间（秒）
SQL_TIMEOUT_SECONDS = settings.SQL_TIMEOUT_SECONDS
# # 最大返回行数
# SQL_MAX_ROWS = settings.SQL_MAX_ROWS


def _sanitize_error(error_msg: str) -> str:
    """清理错误信息，避免暴露数据库内部细节"""
    # 替换掉具体的表名、列名等敏感信息
    sanitized = error_msg
    # 只保留用户可理解的部分
    if "Unknown column" in sanitized:
        return "查询失败：引用了不存在的字段"
    if "Table" in sanitized and "doesn't exist" in sanitized:
        return "查询失败：引用了不存在的表"
    if "Access denied" in sanitized:
        return "数据库连接认证失败"
    if "timeout" in sanitized.lower() or "max_execution_time" in sanitized.lower():
        return "查询超时，请缩小查询范围或增加筛选条件"
    return "查询执行失败，请检查 SQL 语句"


async def execute_sql(
        data_source_id: int,
        sql: str,
        db: AsyncSession
) -> dict:
    """
    在目标数据库上执行 SQL 查询

    参数:
        db: 系统 MySQL 的 Session（用于读取数据源配置）
        data_source: 数据源配置对象（包含 host/port/db_name 等）
        sql: 用户确认后的 SQL

    返回:
        {
            "columns": ["col1", "col2", ...],
            "rows": [{"col1": val1, "col2": val2}, ...],
            "row_count": 100,
            "execution_time_ms": 150,
            "status": "success" / "error" / "timeout",
            "error_message": "..." (仅失败时有)
        }
    """
    # 获取数据库信息
    data_source = await data_sources.get_data_sources_by_id(db, data_source_id)

    host = data_source.host
    port = data_source.port
    db_name = data_source.db_name
    db_user = data_source.db_user
    # 解密数据库密码
    db_password = decrypt_password(data_source.encrypted_password)

    connect_url = f"mysql+aiomysql://{db_user}:{db_password}@{host}:{port}/{db_name}?charset=utf8mb4"

    # 创建数据库引擎
    async_engine = create_async_engine(connect_url,
                                       echo=True,
                                       connect_args={"connect_timeout": 5}  # 连接超时5秒
                                       )

    # 执行sql
    start_time = time.time()
    try:
        async with async_engine.connect() as conn:
            # 设置查询超时
            await conn.execute(text("SET SESSION max_execution_time = :timeout"), {"timeout": SQL_TIMEOUT_SECONDS * 1000})
            result = await conn.execute(text(sql))

            columns = list(result.keys())
            rows = [dict(zip(columns, row)) for row in result.fetchall()]

            execution_time_ms = int((time.time() - start_time) * 1000)

            return {
                "query_columns": columns,
                "query_rows": rows,
                "query_rows_count": len(rows),
                "query_status": "success",
                "execution_time_ms": execution_time_ms,
            }

    except Exception as e:
        execution_time_ms = int((time.time() - start_time) * 1000)
        error_msg = str(e)

        # 判断是否超时
        status = "timeout" if execution_time_ms >= SQL_TIMEOUT_SECONDS * 1000 else "error"

        return {
            "query_columns": [],
            "query_rows": [],
            "query_rows_count": 0,
            "query_status": status,
            "execution_time_ms": execution_time_ms,
            "query_error": _sanitize_error(error_msg),
        }

    finally:
        await async_engine.dispose(close=True) # # 用完立即销毁连接池，避免连接泄漏



