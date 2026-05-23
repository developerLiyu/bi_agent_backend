from sqlalchemy import Column, BigInteger, String, Integer, Text, DateTime, func
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import declarative_base

from app.database import Base


class DataSource(Base):
    """
    数据源配置表 ORM 模型
    对应数据库表：data_sources
    """
    __tablename__ = 'data_sources'

    # 表配置：引擎、字符集、排序规则（与原表完全一致）
    __table_args__ = (
        {'mysql_engine': 'InnoDB',
         'mysql_charset': 'utf8mb4',
         'mysql_collate': 'utf8mb4_unicode_ci',
         'comment': '数据源配置表'}
    )

    # 主键
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
        comment='主键'
    )

    # 数据源名称（唯一约束）
    name = Column(
        String(128),
        nullable=False,
        unique=True,  # 对应唯一索引 uk_name
        comment='数据源名称，唯一'
    )

    # 数据库主机地址
    host = Column(
        String(255),
        nullable=False,
        comment='数据库主机地址'
    )

    # 数据库端口（默认3306）
    port = Column(
        Integer,
        nullable=False,
        default=3306,
        comment='数据库端口'
    )

    # 数据库名称
    db_name = Column(
        String(128),
        nullable=False,
        comment='数据库名称'
    )

    # 数据库用户名
    db_user = Column(
        String(128),
        nullable=False,
        comment='数据库用户名'
    )

    # AES 加密密码（TEXT 类型，非空）
    encrypted_password = Column(
        Text,
        nullable=False,
        comment='AES加密后的数据库密码'
    )

    # 额外连接参数（MySQL JSON 类型，可空）
    connection_params = Column(
        JSON,
        nullable=True,
        comment='额外连接参数，如 {"charset": "utf8mb4"}'
    )

    # 数据源描述（TEXT 类型，可空）
    description = Column(
        Text,
        nullable=True,
        comment='数据源描述'
    )

    # 创建者用户ID（普通索引）
    created_by = Column(
        BigInteger,
        nullable=False,
        index=True,  # 对应普通索引 idx_created_by
        comment='创建者用户ID'
    )

    # 创建时间（自动生成当前时间）
    created_at = Column(
        DateTime,
        nullable=False,
        default=func.now(),
        comment='创建时间'
    )

    # 更新时间（自动更新）
    updated_at = Column(
        DateTime,
        nullable=False,
        default=func.now(),
        onupdate=func.now(),
        comment='更新时间'
    )