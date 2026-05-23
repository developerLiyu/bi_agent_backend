from sqlalchemy import Column, BigInteger, String, Boolean, DateTime, func

from app.database import Base


class User(Base):
    """
    用户表ORM模型
    对应数据库表：users
    """
    # 表名（必须与数据库一致）
    __tablename__ = 'users'

    # 表引擎/字符集配置（可选，建表时生效）
    __table_args__ = (
        {'mysql_engine': 'InnoDB', 'mysql_charset': 'utf8mb4', 'mysql_collate': 'utf8mb4_unicode_ci'}
    )

    # 主键ID
    id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
        comment='主键'
    )

    # 登录账号（唯一，非空）
    username = Column(
        String(64),
        nullable=False,
        unique=True,
        comment='登录账号，唯一'
    )

    # 密码哈希值（bcrypt加密）
    password_hash = Column(
        String(255),
        nullable=False,
        comment='密码哈希值(bcrypt)'
    )

    # 显示名称（默认空字符串）
    display_name = Column(
        String(64),
        default='',
        comment='显示名称'
    )

    # 用户角色（默认普通用户）
    role = Column(
        String(16),
        nullable=False,
        default='user',
        comment='角色: user=业务用户, admin=管理员'
    )

    # 是否启用（默认启用）
    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        comment='是否启用: 1=启用, 0=禁用'
    )

    # 创建时间（自动生成当前时间）
    created_at = Column(
        DateTime,
        nullable=False,
        default=func.now(),
        comment='创建时间'
    )

    # 更新时间（自动更新当前时间）
    updated_at = Column(
        DateTime,
        nullable=False,
        default=func.now(),
        onupdate=func.now(),
        comment='更新时间'
    )