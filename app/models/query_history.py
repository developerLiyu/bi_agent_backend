from sqlalchemy import Column, BigInteger, String, Text, Integer, DateTime, func
from sqlalchemy.orm import declarative_base

from app.database import Base


class QueryHistory(Base):
    """
    查询历史记录表 ORM 模型
    对应数据库表：query_history
    """
    __tablename__ = 'query_history'

    # 表配置：MySQL引擎、字符集、排序规则、表注释
    __table_args__ = (
        {
            'mysql_engine': 'InnoDB',
            'mysql_charset': 'utf8mb4',
            'mysql_collate': 'utf8mb4_unicode_ci',
            'comment': '查询历史记录表'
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

    # 关联的消息ID（可空，单列索引）
    message_id = Column(
        BigInteger,
        nullable=True,
        index=True,  # 对应索引 idx_message
        comment='关联的消息ID'
    )

    # 执行的SQL文本（非空长文本）
    sql_text = Column(
        Text,
        nullable=False,
        comment='执行的SQL文本'
    )

    # 执行状态（非空）
    status = Column(
        String(16),
        nullable=False,
        comment='执行状态: success=成功, error=失败, timeout=超时'
    )

    # 错误信息（可空长文本）
    error_message = Column(
        Text,
        nullable=True,
        comment='错误信息(如果失败)'
    )

    # 结果摘要（可空长文本）
    result_summary = Column(
        Text,
        nullable=True,
        comment='结果摘要: 列名+前5行+总行数'
    )

    # 结果行数（默认0）
    row_count = Column(
        Integer,
        default=0,
        comment='结果行数'
    )

    # 执行耗时（毫秒，可空）
    execution_time_ms = Column(
        Integer,
        nullable=True,
        comment='执行耗时(毫秒)'
    )

    # 创建时间（自动填充当前时间）
    created_at = Column(
        DateTime,
        nullable=False,
        default=func.now(),
        comment='创建时间'
    )