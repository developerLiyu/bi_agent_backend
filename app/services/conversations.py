import json
from sqlalchemy.ext.asyncio import AsyncSession
from app.curd import conversations, messages, query_history
from app.graph.graph import start_workflow, resume_workflow
from app.schemas.chat import ChatRequest, ChatResponse, ConfirmRequest
from app.schemas.conversations import ConversationResponse, ConversationCreate, ConversationDetailResponse, \
    MessageResponse
from app.utils.chat_utils import init_redis_context, delete_redis_context
from app.utils.response import response


async def list_conversations_service(db: AsyncSession, user_id: int):
    """
    查询指定用户会话列表
    :param db:
    :param id:
    :return:
    """
    orm_list = await conversations.get_conversations_list_by_user_id(db, user_id)
    if orm_list:
        data = [ConversationResponse.model_validate(orm) for orm in orm_list]
        return response(code=0, message="获取会话列表成功", data=data)

    return response(code=0, message="未找到该用户会话列表")


async def create_conversations_service(db: AsyncSession, user_id: int, request_data: ConversationCreate):
    """
    创建新会话记录，并初始化会话信息到redis中
    :param db:
    :param user_id:
    :param data:
    :return:
    """
    # 创建会话记录
    data = {
        "user_id": user_id,
        "data_source_id": request_data.data_source_id,
        "title": request_data.title or "新对话",
        "status": "active"
    }
    orm = await conversations.create_conversations(data, db)

    # 初始化会话信息到redis中
    await init_redis_context(orm.id)

    data = ConversationResponse.model_validate(orm)

    return response(code=0, message="创建会话成功", data=data)


async def get_conversation_service(db: AsyncSession, user_id: int, conversation_id: int):
    """
    获取会话详情
    步骤：
    （1）校验当前会话是否属于该用户并获取会话信息
    （2）获取该会话的所有消息信息（升序排序）
    :param db:
    :param user_id: 用户id
    :param conversation_id: 会话id
    :return:
    """
    # 校验当前会话是否属于该用户
    conversation_orm_obj = await conversations.get_conversations_by_id_and_user_id(db, conversation_id, user_id)
    if not conversation_orm_obj:
        return response(code=-1, message="未找到该用户会话")

    # 获取该会话的所有消息信息（升序排序）
    messages_orm_list = await messages.get_messages_list_by_conversation_id(db, conversation_id)

    # 手动构建响应数据，确保 messages 字段存在
    data = ConversationDetailResponse(
        id=conversation_orm_obj.id,
        title=conversation_orm_obj.title,
        data_source_id=conversation_orm_obj.data_source_id,
        status=conversation_orm_obj.status,
        created_at=conversation_orm_obj.created_at,
        updated_at=conversation_orm_obj.updated_at,
        messages=[MessageResponse.model_validate(message_orm) for message_orm in messages_orm_list]
    )

    return response(code=0, message="获取会话详情成功", data=data)


async def delete_conversation_service(db: AsyncSession, user_id: int, conversation_id: int):
    """
    删除会话
    （1）验证当前会话是否属于该用户会话
    （2）删除该会话下所有消息
    （3）删除该会话
    （4）删除该会话的redis缓存
    :param db:
    :param user_id:
    :param conversation_id:
    :return:
    """
    # 校验当前会话是否属于该用户
    conversation_orm_obj = await conversations.get_conversations_by_id_and_user_id(db, conversation_id, user_id)
    if not conversation_orm_obj:
        return response(code=-1, message="未找到该用户会话")

    # 删除该会话下的所有查询历史记录
    await query_history.delete_query_history_by_conversation_id(conversation_id, db)

    # 删除该会话下所有消息
    await messages.delete_messages_by_conversation_id(conversation_id, db)

    # 删除该会话
    await conversations.delete_conversations_by_id(conversation_id, db)

    # 删除该会话的redis缓存
    await delete_redis_context(conversation_id)

    return response(code=0, message="删除会话成功")


async def chat_service(db: AsyncSession, user_id: int, conversation_id: int, data: ChatRequest):
    """
    开启对话
    步骤：
    （1）校验当前会话是否属于该用户
    （2）构造聊天请求参数
    （3）构造配置
    （4）执行图
    （5）组装返回结果
    :param db:
    :param user_id:
    :param conversation_id:
    :param data:
    :return:
    """
    # 校验当前会话是否属于该用户
    conversation_orm_obj = await conversations.get_conversations_by_id_and_user_id(db, conversation_id, user_id)
    if not conversation_orm_obj:
        return response(code=-1, message="未找到该用户会话")

    # 构造聊天请求参数
    input_data = {
        "conversation_id": conversation_id,
        "user_question": data.user_question,
        "data_source_id": data.data_source_id,
        "retry_count": 0,
    }

    # 构造配置
    config = {
        "configurable": {
            "thread_id": str(conversation_id),
            "db": db,
        }
    }

    # 执行图
    result = await start_workflow(input_data, config)

    # 构造返回结果
    response_data = None
    message_id = result.get("message_id")
    if message_id:
        message_orm_obj = await messages.get_messages_by_id(db, message_id)
        if message_orm_obj:
            # 解析 metadata_json（如果是字符串）
            metadata = message_orm_obj.metadata_json
            if isinstance(metadata, str):
                metadata = json.loads(metadata) if metadata else {}
            else:
                metadata = metadata or {}

            response_data = ChatResponse(
                message_id=message_id,
                msg_type=message_orm_obj.msg_type,
                content=message_orm_obj.content,
                sql=metadata.get("sql"),
                # query_rows=metadata.get("query_rows"),
                # result_summary=metadata.get("result_summary"),
                # query_columns=metadata.get("query_columns"),
                # row_count=metadata.get("row_count"),
                # chart_config=metadata.get("chart_config"),
                # text_analysis=metadata.get("text_analysis"),
            )

    return response(code=0, message="AI 响应成功", data=response_data)



async def resume_service(db: AsyncSession, user_id: int, conversation_id: int, data: ConfirmRequest):
    """
    确认sql
    步骤：
    （1）校验当前会话是否属于该用户
    （2）构造聊天请求参数
    （3）构造配置
    （4）执行图
    （5）组装返回结果
    :param db:
    :param user_id:
    :param conversation_id:
    :param data:
    :return:
    """
    # 校验当前会话是否属于该用户
    conversation_orm_obj = await conversations.get_conversations_by_id_and_user_id(db, conversation_id, user_id)
    if not conversation_orm_obj:
        return response(code=-1, message="未找到该用户会话")

    # 构造聊天请求参数
    input_data = {
        "conversation_id": conversation_id,
        "data_source_id": data.data_source_id,
        "user_confirmed": data.user_confirmed,
        "user_cancelled": data.user_cancelled,
        "confirmed_sql": data.confirmed_sql,
    }

    # 构造配置
    config = {
        "configurable": {
            "thread_id": str(conversation_id),
            "db": db,
        }
    }

    # 执行图
    result = await resume_workflow(input_data, config)

    # 构造返回结果
    response_data = None
    message_id = result.get("message_id")
    if message_id:
        message_orm_obj = await messages.get_messages_by_id(db, message_id)
        if message_orm_obj:
            # 解析 metadata_json（如果是字符串）
            metadata = message_orm_obj.metadata_json
            if isinstance(metadata, str):
                metadata = json.loads(metadata) if metadata else {}
            else:
                metadata = metadata or {}

            response_data = ChatResponse(
                message_id=message_id,
                msg_type=message_orm_obj.msg_type,
                content=message_orm_obj.content,
                sql=metadata.get("sql"),
                query_rows=result.get("query_rows"),
                result_summary=metadata.get("result_summary"),
                query_columns=metadata.get("query_columns"),
                row_count=metadata.get("row_count"),
                chart_config=metadata.get("chart_config"),
                text_analysis=metadata.get("text_analysis"),
            )

    return response(code=0, message="AI 响应成功", data=response_data)

