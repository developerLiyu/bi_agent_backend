from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

from app.config import settings
from app.utils.logger_handler import logger

# 获取异步引擎
engine = create_async_engine(
    settings.MYSQL_URL, # 数据库连接字符串
    echo=True, # 是否打印sql
    pool_size=10, # 连接池大小(持久连接数)
    max_overflow=20, # 连接池溢出时最大连接数
    pool_pre_ping=True, # 检测连接是否可用，确保每次使用的连接都是活的
)

# 获取本地工厂
async_session = async_sessionmaker(
    bind=engine, # 绑定引擎
    class_=AsyncSession, # 异步会话类型
    expire_on_commit=False, # 是否在提交时关闭会话
)

# 依赖注入：获取数据库session
async def get_db():
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.exception("操作出现异常，执行回滚")
            raise e
        finally:
            await session.close()



class Base(DeclarativeBase):
    """SQLAlchemy 模型基类"""
    pass


