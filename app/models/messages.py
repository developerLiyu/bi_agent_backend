from sqlalchemy import Column, BigInteger, String, Text, DateTime, func, Index
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import declarative_base

from app.database import Base


class Message(Base):
    """
    对话消息表 ORM 模型
    对应数据库表：messages
    """
    __tablename__ = 'messages'

    # 表配置：联合索引 + MySQL引擎/字符集/表注释
    __table_args__ = (
        # 联合索引：idx_conv_created (conversation_id, created_at)
        Index('idx_conv_created', 'conversation_id', 'created_at'),
        # MySQL 表属性配置
        {
            'mysql_engine': 'InnoDB',
            'mysql_charset': 'utf8mb4',
            'mysql_collate': 'utf8mb4_unicode_ci',
            'comment': '对话消息表'
        }
    )

    # 主键ID
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
        comment='主键'
    )

    # 对话ID（单列索引）
    conversation_id = Column(
        BigInteger,
        nullable=False,
        index=True,  # 对应索引 idx_conversation
        comment='对话ID'
    )

    # 消息角色
    role = Column(
        String(16),
        nullable=False,
        comment='角色: user=用户, assistant=AI'
    )

    # 消息正文
    content = Column(
        Text,
        nullable=False,
        comment='消息正文'
    )

    # 消息类型（默认文本）
    msg_type = Column(
        String(32),
        nullable=False,
        default='text',
        comment='消息类型: text=文本, sql_confirm=SQL确认, sql_result=查询结果, error=错误'
    )

    # 额外数据（JSON类型，可空）
    metadata_json = Column(
        JSON,
        nullable=True,
        comment='额外数据，如 {"sql": "SELECT ...", "chart_config": {...}, "result_preview": [...]}'
    )

    # 创建时间（自动填充）
    created_at = Column(
        DateTime,
        nullable=False,
        default=func.now(),
        comment='创建时间'
    )