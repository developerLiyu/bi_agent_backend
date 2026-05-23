import json
from sqlalchemy.ext.asyncio import AsyncSession

from app.curd import table_metadata
from app.database import get_db


async def get_table_schema_text(data_source_id: int, db: AsyncSession) -> str:
    """获取数据源的表结构信息，格式化为 Prompt 友好的文本

    输出格式示例：
    ---
    表名: orders (订单表) - 约 50000 行
    字段:
      - id: bigint, 主键, 自增 - 订单ID
      - order_no: varchar(64) - 订单编号
      - customer_id: bigint - 客户ID
      - total_amount: decimal(12,2) - 订单总金额
      - order_status: tinyint - 订单状态(0=待付款,1=已付款,2=已发货,3=已完成,4=已取消)
      - created_at: datetime - 创建时间
    ---
    """

    # 查询该数据源的所有表结构
    orm_list = await table_metadata.get_table_metadata_list_by_ds_id(db, data_source_id)

    if not orm_list:
        return "（未找到表结构信息，请先配置数据源并刷新表结构）"

    parts = []
    for orm in orm_list:
        table_name = orm.table_name
        table_comment = orm.table_comment or ""
        row_count = orm.row_count or 0
        columns = json.loads(orm.columns_json) if isinstance(orm.columns_json, str) else orm.columns_json

        header = f"表名: {table_name}"
        if table_comment:
            header += f" ({table_comment})"
        header += f" - 约 {row_count} 行"

        col_lines = []
        for col in columns:
            parts_line = f"  - {col['name']}: {col['type']}"
            if col.get("is_primary"):
                parts_line += ", 主键"
            if col.get("comment"):
                parts_line += f" - {col['comment']}"
            col_lines.append(parts_line)

        parts.append(header + "\n字段:\n" + "\n".join(col_lines))

    return "\n---\n".join(parts)


