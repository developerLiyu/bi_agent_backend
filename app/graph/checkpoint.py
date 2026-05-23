# D:/PycharmProjects/bi_agent_backend/app/graph/checkpoint.py
from redis import Redis
from app.graph.redis_checkpoint import SimpleRedisSaver
from app.config import settings
import warnings

# 抑制 LangGraph 的 deprecation warning
warnings.filterwarnings('ignore', category=PendingDeprecationWarning)


def get_checkpoint_redis_key_prefix(conversation_id: int):
    """
    获取状态缓存的key前缀
    :param conversation_id:
    :return:
    """
    return f"{settings.REDIS_KEY_PREFIX}:{conversation_id}:checkpoint"


def get_redis_checkpointer(checkpoint_prefix: str, ttl_seconds: int) -> SimpleRedisSaver:
    """
    获取 Redis checkpoint saver（单例）
    使用自定义的 SimpleRedisSaver，不需要 RediSearch 模块
    
    checkpoint_prefix：key前缀
    ttl_seconds：过期时间
    """
    global _redis_checkpointer

    if _redis_checkpointer is None:
        # 创建 Redis 连接
        redis_client = Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD,
            db=settings.REDIS_DB,
            decode_responses=False,
        )

        # 创建自定义的 SimpleRedisSaver
        _redis_checkpointer = SimpleRedisSaver(
            redis_client=redis_client,
            key_prefix=checkpoint_prefix,
            ttl_seconds=ttl_seconds,
        )

    return _redis_checkpointer


# 单例
_redis_checkpointer = None

