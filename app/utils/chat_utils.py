from typing import Optional, Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.curd import messages, query_history, conversations
from app.database import get_db
from app.models.query_history import QueryHistory
from app.utils import redis_pool


def get_context_redis_key(conversation_id: int):
    """
    获取会话上下文缓存的key
    :param conversation_id:
    :return:
    """
    return f"{settings.REDIS_KEY_PREFIX}:{conversation_id}:context"


async def init_redis_context(conversation_id: int):
    """
    初始化会话上下文
    :param conversation_id:会话ID
    :return:
    """
    key = get_context_redis_key(conversation_id)
    data = {
        "messages": []
    }
    await redis_pool.set_cache(key, data, settings.REDIS_CONTEXT_TTL_SECONDS)


async def delete_redis_context(conversation_id: int):
    """
    初始化会话上下文
    :param conversation_id:会话ID
    :return:
    """
    key = get_context_redis_key(conversation_id)
    data = {
        "messages": []
    }
    await redis_pool.redis_client.delete(key)


async def update_redis_context(conversation_id: int, role: str, content: str,
                       msg_type: str = "text", metadata_json: Optional[dict] = None):
    """
    更新消息到缓存中
    :param conversation_id:
    :param role:
    :param content:
    :param msg_type:
    :param metadata_json:
    :return:
    """
    # 获取缓存中的消息列表，没有则创建一个空列表
    key = get_context_redis_key(conversation_id)
    context_data_redis = await redis_pool.get_json_cache(key)
    if not context_data_redis:
        context_data_redis = {
            "messages": []
        }
    messages_data = context_data_redis.get("messages", [])

    # 整理要添加的消息信息
    one_message_info: dict[str, Any] = {
        "role": role,
        "content": content[:500], # 截取文本内容，避免缓存数据过大
        "msg_type": msg_type
    }
    if "sql_confirm" == msg_type and metadata_json:
        # 如果是sql确认消息，则添加sql信息
        one_message_info["sql"] = metadata_json.get("sql", "")
    elif "sql_result" == msg_type and metadata_json:
        # 如果是sql查询结果消息，则添加sql查询结果信息
        one_message_info["result_summary"] = metadata_json.get("result_summary", [])

    # 添加新消息到消息列表中
    messages_data.append(one_message_info)

    # 如果redis缓存中的消息列表长度超过限制，只保留最新的数据
    max_length = settings.REDIS_MAX_CONTEXT_ROUNDS * 2 # 轮数 * 2
    if len(messages_data) > max_length:
        messages_data = messages_data[-max_length:]

    # 添加消息到redis缓存中
    context_data_redis["messages"] = messages_data
    await redis_pool.set_cache(key, context_data_redis, settings.REDIS_CONTEXT_TTL_SECONDS)


async def rebuild_context_from_db(db: AsyncSession, conversation_id: int) -> list[dict[str, Any]]:
    """
    重建redis缓存
    逻辑：
    （1）从数据库中获取消息列表
    （2）将消息列表添加到redis缓存中。如果数据库没有记录，则添加初始化redis缓存
    :param db:
    :param conversation_id:
    :return: 消息列表，如果没有信息的话，返回空list
    """
    # 获取key
    key = get_context_redis_key(conversation_id)

    # 从数据库中获取消息列表
    messages_data = []

    message_orm_list = await messages.get_messages_list_by_conversation_id(db, conversation_id)
    if message_orm_list:
        # 数据库中有记录，添加到redis缓存中

        # 只保留设定长度的最新信息，避免缓存数据过大
        max_length = settings.REDIS_MAX_CONTEXT_ROUNDS * 2
        for message_orm in message_orm_list[-max_length:]:

            role, content, msg_type, metadata_json = message_orm.role, message_orm.content, message_orm.msg_type, message_orm.metadata_json

            one_message_info: dict[str, Any] = {
                "role": role,
                "content": content[:500],  # 截取文本内容，避免缓存数据过大
                "msg_type": msg_type
            }
            if "sql_confirm" == msg_type and metadata_json and metadata_json["sql"]:
                # 如果是sql确认消息，则添加sql信息
                one_message_info["sql"] = metadata_json.get("sql", None)
            elif "sql_result" == msg_type and metadata_json and metadata_json["result_summary"]:
                # 如果是sql查询结果消息，则添加sql查询结果信息
                one_message_info["result_summary"] = metadata_json.get("result_summary", None)

            # 添加消息到消息列表中
            messages_data.append(one_message_info)

        # 重新添加消息到redis缓存中
        context_data_redis = {
            "messages": messages_data
        }
        await redis_pool.set_cache(key, context_data_redis, settings.REDIS_CONTEXT_TTL_SECONDS)
    else:
        # 如果数据库中没有记录，则初始化redis缓存
        await init_redis_context(conversation_id)

    return messages_data


async def get_context_from_redis(conversation_id: int, db: AsyncSession) -> list[dict[str, Any]]:
    """
    获取redis中的消息缓存信息
    逻辑：
    （1）先从redis中获取
    （2）如果redis中没有（没存或者过期），从数据库中获取，并重新建立redis缓存
    :param db:
    :param conversation_id:
    :return: 消息列表，redis缓存和数据库中都没有信息的话，返回空list
    """
    # 获取缓存中的消息列表
    key = get_context_redis_key(conversation_id)
    context_data_redis =  await redis_pool.get_json_cache(key)
    if context_data_redis:
        return context_data_redis.get("messages", [])

    # 如果redis中没有（没存或者过期），从数据库中获取，并重新建立redis缓存
    return await rebuild_context_from_db(db, conversation_id)


async def save_message_and_update_redis(db: AsyncSession,
                       conversation_id: int, role: str, content: str,
                       msg_type: str = "text", metadata_json: Optional[dict] = None):
    """
    保存消息记录
    逻辑：
    （1）保存消息记录
    （2）添加到redis缓存中
    :param db:
    :param conversation_id:
    :param role:
    :param content:
    :param msg_type:
    :param metadata_json:
    :return:
    """
    # 保存消息记录
    data = {
        "conversation_id": conversation_id,
        "role": role,
        "content": content,
        "msg_type": msg_type,
        "metadata_json": metadata_json
    }
    message_orm = await messages.create_messages(data, db)

    # 更新redis缓存中
    await update_redis_context(conversation_id, role, content, msg_type, metadata_json)

    return message_orm


def generate_result_summary(columns: list[str], rows: list[dict]) -> str:
    """
    生成查询结果摘要（用于 Redis 上下文缓存）

    格式：列名 + 前 5 行 + 总行数
    """
    if not columns or not rows:
        return "（查询结果为空）"

    summary = f"列: {', '.join(columns)}\n"
    summary += f"前 5 行:\n"
    for i, row in enumerate(rows[:5]):
        row_str = ", ".join(f"{col}={row.get(col)}" for col in columns)
        summary += f"  {row_str}\n"
    summary += f"总行数: {len(rows)}"

    return summary


async def save_query_history(data: dict, db: AsyncSession) -> QueryHistory:
    """保存查询历史记录"""
    return await query_history.create_query_history(data, db)



async def update_conversation_title(db: AsyncSession, conversation_id: int, title: str):
    """
    更新对话标题（可以用用户的第一条消息自动生成）
    :param db:
    :param conversation_id:
    :param title:
    :return:
    """
    data = {
        "title": title
    }

    orm_obj = await conversations.update_conversations(conversation_id, data, db)

    return orm_obj

