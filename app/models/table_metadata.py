from sqlalchemy import Column, BigInteger, String, DateTime, func, Index
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import declarative_base

from app.database import Base


class TableMetadata(Base):
    """
    数据源表结构元数据 ORM 模型
    对应数据库表：table_metadata
    """
    __tablename__ = 'table_metadata'

    # 表配置：引擎、字符集、排序规则、表注释 + 联合索引定义
    __table_args__ = (
        # 联合索引：idx_table_lookup (data_source_id, table_name)
        Index('idx_table_lookup', 'data_source_id', 'table_name'),
        # MySQL 表属性配置
        {
            'mysql_engine': 'InnoDB',
            'mysql_charset': 'utf8mb4',
            'mysql_collate': 'utf8mb4_unicode_ci',
            'comment': '数据源表结构元数据'
        }
    )

    # 主键ID
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
        comment='主键'
    )

    # 关联数据源ID（单列索引）
    data_source_id = Column(
        BigInteger,
        nullable=False,
        index=True,  # 对应单列索引 idx_data_source
        comment='关联数据源ID'
    )

    # 表名
    table_name = Column(
        String(128),
        nullable=False,
        comment='表名'
    )

    # 表注释（默认空字符串）
    table_comment = Column(
        String(512),
        default='',
        comment='表注释'
    )

    # 列信息JSON数组（非空）
    columns_json = Column(
        JSON,
        nullable=False,
        comment='列信息JSON数组，如 [{"name":"id","type":"bigint","comment":"主键","is_primary":true}]'
    )

    # 表行数（默认0）
    row_count = Column(
        BigInteger,
        default=0,
        comment='表行数'
    )

    # 最近一次刷新时间
    refreshed_at = Column(
        DateTime,
        nullable=False,
        default=func.now(),
        comment='最近一次刷新时间'
    )

    # 创建时间
    created_at = Column(
        DateTime,
        nullable=False,
        default=func.now(),
        comment='创建时间'
    )