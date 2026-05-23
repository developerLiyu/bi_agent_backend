from sqlalchemy import Column, BigInteger, String, Integer, Text, DateTime, func

from app.database import Base


class KnowledgeDocument(Base):
    """
    知识库文档表 ORM 模型
    对应数据库表：knowledge_documents
    """
    __tablename__ = 'knowledge_documents'

    # 表配置：引擎、字符集、排序规则、表注释
    __table_args__ = (
        {
            'mysql_engine': 'InnoDB',
            'mysql_charset': 'utf8mb4',
            'mysql_collate': 'utf8mb4_unicode_ci',
            'comment': '知识库文档表'
        }
    )

    # 主键ID
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
        comment='主键'
    )

    # 上传者用户ID（普通索引）
    uploaded_by = Column(
        BigInteger,
        nullable=False,
        index=True,  # 对应索引 idx_uploaded_by
        comment='上传者用户ID'
    )

    # 原始文件名
    file_name = Column(
        String(255),
        nullable=False,
        comment='原始文件名'
    )

    # 服务器存储路径
    file_path = Column(
        String(512),
        nullable=False,
        comment='服务器存储路径'
    )

    # 文件大小（字节，默认0）
    file_size = Column(
        BigInteger,
        default=0,
        comment='文件大小(字节)'
    )

    # 文件类型
    file_type = Column(
        String(16),
        nullable=False,
        comment='文件类型: txt, md, pdf'
    )

    # 文档状态（默认处理中）
    status = Column(
        String(16),
        nullable=False,
        default='processing',
        comment='状态: processing=处理中, completed=已完成, failed=失败'
    )

    # 分块数量（默认0）
    chunk_count = Column(
        Integer,
        default=0,
        comment='分块数量'
    )

    # 失败错误信息（可空TEXT）
    error_message = Column(
        Text,
        nullable=True,
        comment='失败原因(如果失败)'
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