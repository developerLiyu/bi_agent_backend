from sqlalchemy import Column, BigInteger, String, DateTime, func, Index
from sqlalchemy.orm import declarative_base

from app.database import Base


class Conversation(Base):
    """
    对话会话表 ORM 模型
    对应数据库表：conversations
    """
    __tablename__ = 'conversations'

    # 表配置：联合索引 + MySQL引擎/字符集/表注释
    __table_args__ = (
        # 联合索引：idx_user_status (user_id, status)
        Index('idx_user_status', 'user_id', 'status'),
        # MySQL 表属性配置
        {
            'mysql_engine': 'InnoDB',
            'mysql_charset': 'utf8mb4',
            'mysql_collate': 'utf8mb4_unicode_ci',
            'comment': '对话会话表'
        }
    )

    # 主键ID
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
        comment='主键'
    )

    # 用户ID（单列索引）
    user_id = Column(
        BigInteger,
        nullable=False,
        index=True,  # 对应索引 idx_user_id
        comment='用户ID'
    )

    # 绑定的数据源ID（单列索引）
    data_source_id = Column(
        BigInteger,
        nullable=False,
        index=True,  # 对应索引 idx_data_source
        comment='绑定的数据源ID'
    )

    # 对话标题（默认值：新对话）
    title = Column(
        String(255),
        default='新对话',
        comment='对话标题'
    )

    # 对话状态（默认：进行中）
    status = Column(
        String(16),
        nullable=False,
        default='active',
        comment='状态: active=进行中, archived=已归档'
    )

    # 创建时间（自动填充）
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