import json
from typing import Optional, Dict, Any
from collections import deque
from redis.asyncio import Redis
from langgraph.checkpoint.base import BaseCheckpointSaver, CheckpointTuple


class CustomJSONEncoder(json.JSONEncoder):
    """自定义 JSON 编码器，处理特殊类型"""

    def default(self, obj):
        if isinstance(obj, deque):
            return {'__type__': 'deque', '__value__': list(obj)}
        elif isinstance(obj, set):
            return {'__type__': 'set', '__value__': list(obj)}
        elif isinstance(obj, bytes):
            return {'__type__': 'bytes', '__value__': obj.decode('utf-8', errors='ignore')}
        try:
            return super().default(obj)
        except TypeError:
            return str(obj)


def custom_json_dumps(obj):
    """自定义 JSON 序列化函数"""
    return json.dumps(obj, cls=CustomJSONEncoder, ensure_ascii=False)


def custom_json_loads(s):
    """自定义 JSON 反序列化函数"""
    if isinstance(s, bytes):
        s = s.decode('utf-8')

    obj = json.loads(s)

    def decode_special_types(d):
        if isinstance(d, dict):
            if d.get('__type__') == 'deque':
                return deque(d['__value__'])
            elif d.get('__type__') == 'set':
                return set(d['__value__'])
            elif d.get('__type__') == 'bytes':
                return d['__value__'].encode('utf-8')
            else:
                return {k: decode_special_types(v) for k, v in d.items()}
        elif isinstance(d, list):
            return [decode_special_types(item) for item in d]
        return d

    return decode_special_types(obj)


class SimpleRedisSaver(BaseCheckpointSaver):
    """
    基于普通 Redis 的简单 Checkpoint Saver
    不需要 RediSearch 模块，使用标准的 Redis 命令
    """

    def __init__(self, redis_client: Redis, key_prefix: str = "checkpoint", ttl_seconds: int = 7200):
        super().__init__()
        self.redis_client = redis_client
        self.key_prefix = key_prefix
        self.ttl_seconds = ttl_seconds

    def _get_checkpoint_key(self, thread_id: str, checkpoint_ns: str = "") -> str:
        """生成 checkpoint 的 Redis key"""
        if checkpoint_ns:
            return f"{self.key_prefix}:{thread_id}:{checkpoint_ns}"
        return f"{self.key_prefix}:{thread_id}"

    def _get_metadata_key(self, thread_id: str, checkpoint_ns: str = "") -> str:
        """生成 metadata 的 Redis key"""
        checkpoint_key = self._get_checkpoint_key(thread_id, checkpoint_ns)
        return f"{checkpoint_key}:metadata"

    def get_tuple(self, config: dict) -> Optional[CheckpointTuple]:
        """同步获取 checkpoint（异步应用不需要实现）"""
        raise NotImplementedError("请使用异步方法 aget_tuple")

    async def aget_tuple(self, config: dict) -> Optional[CheckpointTuple]:
        """异步获取 checkpoint"""
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")

        checkpoint_key = self._get_checkpoint_key(thread_id, checkpoint_ns)
        metadata_key = self._get_metadata_key(thread_id, checkpoint_ns)

        try:
            # 获取 checkpoint 数据
            checkpoint_data = await self.redis_client.get(checkpoint_key)
            if not checkpoint_data:
                return None

            # 反序列化 checkpoint
            checkpoint = custom_json_loads(checkpoint_data)

            # 获取 metadata
            metadata_data = await self.redis_client.get(metadata_key)
            metadata = custom_json_loads(metadata_data) if metadata_data else {}

            # 获取 parent checkpoint ID
            parent_checkpoint_id = metadata.get("parent_checkpoint_id")

            return CheckpointTuple(
                config=config,
                checkpoint=checkpoint,
                metadata=metadata,
                parent_config={"configurable": {"thread_id": thread_id, "checkpoint_ns": checkpoint_ns,
                                                "checkpoint_id": parent_checkpoint_id}} if parent_checkpoint_id else None,
            )
        except Exception as e:
            print(f"❌ 获取 checkpoint 失败: {e}")
            return None

    def put(self, config: dict, checkpoint: dict, metadata: dict, new_versions: Optional[dict] = None,
            **kwargs) -> dict:
        """同步保存 checkpoint（异步应用不需要实现）"""
        raise NotImplementedError("请使用异步方法 aput")

    async def aput(self, config: dict, checkpoint: dict, metadata: dict, new_versions: Optional[dict] = None,
                   **kwargs) -> dict:
        """异步保存 checkpoint

        Args:
            config: 配置信息
            checkpoint: checkpoint 数据
            metadata: 元数据
            new_versions: 新版本信息（LangGraph 内部使用）
            **kwargs: 其他参数
        """
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")

        checkpoint_key = self._get_checkpoint_key(thread_id, checkpoint_ns)
        metadata_key = self._get_metadata_key(thread_id, checkpoint_ns)

        try:
            # 序列化数据为 JSON 字符串
            checkpoint_data = custom_json_dumps(checkpoint)
            metadata_data = custom_json_dumps(metadata)

            # 保存到 Redis（异步操作）
            await self.redis_client.set(checkpoint_key, checkpoint_data)
            await self.redis_client.set(metadata_key, metadata_data)

            # 设置过期时间
            if self.ttl_seconds > 0:
                await self.redis_client.expire(checkpoint_key, self.ttl_seconds)
                await self.redis_client.expire(metadata_key, self.ttl_seconds)

            # 返回新的配置
            new_config = {
                "configurable": {
                    **config["configurable"],
                    "checkpoint_id": checkpoint.get("id"),
                }
            }

            return new_config
        except Exception as e:
            print(f"❌ 保存 checkpoint 失败: {e}")
            raise

    def list(self, config: Optional[dict], *, filter: Optional[Dict[str, Any]] = None, before: Optional[dict] = None,
             limit: Optional[int] = None) -> list:
        """同步列出 checkpoints（异步应用不需要实现）"""
        raise NotImplementedError("请使用异步方法 alist")

    async def alist(self, config: Optional[dict], *, filter: Optional[Dict[str, Any]] = None,
                    before: Optional[dict] = None, limit: Optional[int] = None) -> list:
        """异步列出 checkpoints"""
        # 简化实现：只返回当前最新的 checkpoint
        if config is None:
            return []

        tuple_result = await self.aget_tuple(config)
        if tuple_result:
            return [tuple_result]
        return []

    def put_writes(self, config: dict, writes: list, task_id: str) -> None:
        """同步保存 writes（异步应用不需要实现）"""
        raise NotImplementedError("请使用异步方法 aput_writes")

    async def aput_writes(self, config: dict, writes: list, task_id: str) -> None:
        """异步保存 writes（用于中断等场景）

        Args:
            config: 配置信息
            writes: 待保存的写入操作列表
            task_id: 任务 ID
        """
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")

        # 生成 writes 的 key
        writes_key = f"{self.key_prefix}:{thread_id}:{checkpoint_ns}:writes:{task_id}" if checkpoint_ns else f"{self.key_prefix}:{thread_id}:writes:{task_id}"

        try:
            # 序列化 writes 数据
            writes_data = custom_json_dumps(writes)

            # 保存到 Redis（异步操作）
            await self.redis_client.set(writes_key, writes_data)

            # 设置过期时间
            if self.ttl_seconds > 0:
                await self.redis_client.expire(writes_key, self.ttl_seconds)
        except Exception as e:
            print(f"❌ 保存 writes 失败: {e}")
            raise

    def get_writes(self, config: dict, task_id: str) -> Optional[list]:
        """同步获取 writes（异步应用不需要实现）"""
        raise NotImplementedError("请使用异步方法 aget_writes")

    async def aget_writes(self, config: dict, task_id: str) -> Optional[list]:
        """异步获取 writes（用于恢复中断时读取待处理的写入操作）

        Args:
            config: 配置信息
            task_id: 任务 ID

        Returns:
            writes 列表，如果不存在则返回 None
        """
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")

        # 生成 writes 的 key
        writes_key = f"{self.key_prefix}:{thread_id}:{checkpoint_ns}:writes:{task_id}" if checkpoint_ns else f"{self.key_prefix}:{thread_id}:writes:{task_id}"

        try:
            # 从 Redis 获取 writes 数据
            writes_data = await self.redis_client.get(writes_key)
            if not writes_data:
                return None

            # 反序列化
            writes = custom_json_loads(writes_data)
            return writes
        except Exception as e:
            print(f"❌ 获取 writes 失败: {e}")
            return None
