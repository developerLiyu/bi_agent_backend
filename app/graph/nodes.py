from datetime import datetime

from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableConfig
from langgraph.types import interrupt
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.graph.state import ConversationState
from app.prompts.system_prompt import nl2sql_retry_prompt_template, nl2sql_prompt_template, analysis_prompt_template, \
    analysis_user_intent_prompt_template
from app.services import nl2sql_service, sql_validator_service
from app.utils.chat_utils import generate_result_summary, save_message_and_update_redis, save_query_history, \
    update_conversation_title
from app.services.query_executor_service import execute_sql
from app.services.visualization_service import detect_chart_type, generate_echarts_config
from app.utils.llm_util import create_parse_chain_for_visualization, create_parse_chain


async def analysis_user_intent_node(state: ConversationState, config: RunnableConfig) -> dict:
    """
    LangGraph 节点：识别用户意图节点
    输入状态: user_question
    输出状态: 用户意图  query_data：查询数据  chat：聊天
    :param state:
    :param config: LangGraph 运行时配置，包含 db 会话
    :return:
    """
    # 从 config 中获取数据库会话
    db: AsyncSession = config.get("configurable", {}).get("db")

    # 从状态中获取状态数据
    user_question = state.get("user_question", "")
    conversation_id = state.get("conversation_id")

    # 更新会话名称
    await update_conversation_title(db, conversation_id, user_question[:20])

    # 保存message信息并更新redis
    # 保存 AI 回复消息（sql_result 类型）
    role = "user"
    content = user_question
    msg_type = "text"
    await save_message_and_update_redis(db, conversation_id, role, content, msg_type, None)

    # 调用模型识别用户意图
    # 组装提示词
    prompt = analysis_user_intent_prompt_template.format(
        user_question=user_question
    )

    # 创建执行链
    chain = create_parse_chain(StrOutputParser())
    # 执行链
    intent = await chain.ainvoke(prompt)

    intent_list = ["query_data", "chat"]

    if intent not in intent_list:
        # 如果大模型识别错误，默认闲聊
        intent = "chat"

    if intent == "chat":
        return {
            "intent": intent,
            "node_info": "analysis_user_intent_node",
            "node_error_info": "抱歉，我的职责是数据分析助手，只专注于数据查询！"
        }
    else:
        return {
            "intent": intent
        }


async def generate_sql_node(state: ConversationState, config: RunnableConfig) -> dict:
    """
    LangGraph 节点：调用 LLM 生成 SQL
    输入状态: user_question, data_source_id, conversation_id
    输出状态: generated_sql
    :param state:
    :return:
    """
    db = config.get("configurable", {}).get("db")

    # 从状态中获取状态数据
    user_question = state.get("user_question", "")
    conversation_id = state.get("conversation_id")
    data_source_id = state.get("data_source_id")

    # 判断是否重试
    retry_count = state.get("retry_count", 0)
    is_retry = retry_count > 0

    # 获取表信息
    table_schema_text = await nl2sql_service.get_table_schema_text(data_source_id, db)

    # 获取rag上下文信息
    rag_context = await nl2sql_service.get_rag_context(user_question)

    # 获取案例信息
    fewshot_examples_context = nl2sql_service.get_fewshot_examples_context(user_question, settings.MAX_EXAMPLE_COUNT)

    # 获取历史消息信息
    history_context = await nl2sql_service.get_history_context(conversation_id, db)

    # 组装提示词
    if is_retry:
        # 重试模式：把错误信息告诉 LLM

        # 重试使用信息
        generated_sql = state.get("generated_sql", "")
        last_error = state.get("last_error", "")

        prompt = nl2sql_retry_prompt_template.format(
            table_schema_text=table_schema_text,
            rag_context=rag_context,
            fewshot_examples_context=fewshot_examples_context,
            history_context=history_context,
            user_question=user_question,
            previous_sql=generated_sql,
            error_message=last_error
        )
    else:
        # 首次生成
        prompt = nl2sql_prompt_template.format(
            table_schema_text=table_schema_text,
            rag_context=rag_context,
            fewshot_examples_context=fewshot_examples_context,
            history_context=history_context,
            user_question=user_question
        )

    # 调用模型生成sql并解析处理sql
    generate_sql = await nl2sql_service.generate_sql_user_llm(prompt)

    return {
        "generated_sql": generate_sql
    }


async def validation_sql_node(state: ConversationState, config: RunnableConfig) -> dict:
    """
    LangGraph 工作流中的  SQL 安全校验节点
    对 LLM 生成的 SQL 做四层安全校验。
    """
    generated_sql = state.get("generated_sql", "")

    is_safe, safe_sql, reason = sql_validator_service.validate_sql_safety(generated_sql)

    # 从 config 中获取数据库会话
    db: AsyncSession = config.get("configurable", {}).get("db")

    if is_safe:
        # 保存 AI 回复消息（sql_confirm 类型）。此操作放到中断之后，防止恢复中断重复执行节点，重复保存
        conversation_id = state.get("conversation_id")
        role = "assistant"
        content = "我为您生成了以下 SQL 查询，请确认后执行："
        msg_type = "sql_confirm"
        metadata_json = {
            "sql": safe_sql
        }
        message_orm = await save_message_and_update_redis(db, conversation_id, role, content, msg_type, metadata_json)

        return {
            "sql_is_safe": True,
            "generated_sql": safe_sql,  # 使用可能追加了 LIMIT 的版本
            "sql_error": "",
            "message_id": message_orm.id
        }
    else:
        # 最后会保存message信息
        return {
            "sql_is_safe": False,
            "generated_sql": generated_sql,
            "sql_error": reason,
            "node_info": "validation_sql_node",
            "node_error_info": f"LLM生成的SQL:{generated_sql}  \n校验失败，原因：{reason}",
            "last_error": f"LLM生成的SQL:{generated_sql}  \n校验失败，原因：{reason}"
        }


async def confirmed_sql_node(state: ConversationState) -> dict | None:
    """
    LangGraph 工作流中的确认sql节点。
    逻辑：
    中断操作：让用户确认是否执行生成的sql，用户也可以修改sql
    """
    generated_sql = state.get("generated_sql", "")

    # 中断，等待用户确认sql
    confirm_info = interrupt({
        "generated_sql": generated_sql,
        "confirm": "请确认是否执行该sql"
    })

    # 处理恢复之后逻辑
    user_confirmed = confirm_info.get("user_confirmed")
    user_cancelled = confirm_info.get("user_cancelled")
    # 获取用户更改的sql，如果用户没有更改，则使用LLM生成的generated_sql
    confirmed_sql = confirm_info.get("confirmed_sql") or generated_sql
    # 更新用户更改的sql
    state["confirmed_sql"] = confirmed_sql

    if user_cancelled:
        # 用户取消了执行
        return {
            "confirmed_sql": confirmed_sql,  # 默认成LLM生成的sql
            "user_confirmed": False,
            "user_cancelled": True,
            "confirm_timestamp": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
            "node_info": "confirmed_sql_node",
            "node_error_info": f"取消执行SQL:{confirmed_sql}"
        }

    if user_confirmed:
        # 用户确认执行sql
        # 再次校验用户修改sql
        is_safe, safe_sql, reason = sql_validator_service.validate_sql_safety(confirmed_sql)

        if is_safe:
            # 校验通过
            return {
                "sql_is_safe": True,
                "sql_error": "",
                "confirmed_sql": safe_sql,  # 校验通过改成校验过程中修改之后的sql（可能加了LIMIT或者修正了LIMIT）
                "user_confirmed": True,
                "user_cancelled": False,
                "confirm_timestamp": datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
            }
        else:
            # 校验失败
            return {
                "sql_is_safe": False,
                "sql_error": reason,
                "confirmed_sql": confirmed_sql,
                "user_confirmed": True,
                "user_cancelled": False,
                "confirm_timestamp": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
                "node_info": "confirmed_sql_node",
                "node_error_info": f"确认之后的SQL:{confirmed_sql}  \n校验失败，原因：{reason}"
            }


async def sql_execution_node(state: ConversationState, config: RunnableConfig) -> dict:
    """
    LangGraph 工作流中的执行sql节点。
    逻辑：
    执行更新sql
    """
    # 从 config 中获取数据库会话
    db: AsyncSession = config.get("configurable", {}).get("db")

    data_source_id = state.get("data_source_id", "")
    confirmed_sql = state.get("confirmed_sql", "")

    result: dict = await execute_sql(data_source_id, confirmed_sql, db)

    query_status = result.get("query_status")
    query_error = result.get("query_error")
    return {
        "query_columns": result.get("query_columns"),
        "query_rows": result.get("query_rows"),
        "query_rows_count": result.get("query_rows_count"),
        "query_status": query_status,
        "query_error": result.get("query_error"),
        "execution_time_ms": result.get("execution_time_ms"),
        "node_info": "sql_execution_node" if query_status != "success" else "",
        "node_error_info": f"执行的SQL:{confirmed_sql}  \n执行失败，原因：{query_error}" if query_status != "success" else ""
    }


async def generate_visualization_node(state: ConversationState) -> dict:
    """
    LangGraph 节点：生成图表配置和文字分析

    输入状态: query_result, query_columns, confirmed_sql
    输出状态: chart_config, text_analysis
    """
    columns = state.get("query_columns", [])
    rows = state.get("query_rows", [])
    query_sql = state.get("confirmed_sql", "")

    if not columns or not rows:
        return {"chart_config": {}, "text_analysis": "查询结果为空，没有数据可供分析。"}

    # 1. 判断图表类型
    chart_type = detect_chart_type(columns, rows)

    # 2. 生成 ECharts 配置
    chart_config = generate_echarts_config(columns, rows, chart_type)

    # 3. 调用 LLM 生成文字分析

    # 准备结果预览（前 10 行）
    result_preview = ""
    for i, row in enumerate(rows[:10]):
        row_str = ", ".join(f"{col}={row.get(col)}" for col in columns)
        result_preview += f"第{i + 1}行: {row_str}\n"

    analysis_prompt = analysis_prompt_template.format(
        query_sql=query_sql,
        result_preview=result_preview,
        columns=", ".join(columns),
        total_rows=len(rows),
    )

    chain = create_parse_chain_for_visualization(StrOutputParser())
    text_analysis = await chain.ainvoke(analysis_prompt)

    return {
        "chart_config": chart_config,
        "text_analysis": text_analysis,
    }


async def save_result_node(state: ConversationState, config: RunnableConfig) -> dict:
    """
    LangGraph 节点：保存完整的查询结果消息
    """
    # 从 config 中获取数据库会话
    db: AsyncSession = config.get("configurable", {}).get("db")

    # 根据执行报错的节点信息，来决定怎么保存结果
    conversation_id = state.get("conversation_id")
    node_info = state.get("node_info", "")
    node_error_info = state.get("node_error_info", "")

    # 保存message数据库对象
    message_orm = None
    if node_info == "analysis_user_intent_node":
        # 执行到分析意图节点，用户闲聊。
        # 操作：保存message信息（assistant，text），无元数据
        role = "assistant"
        content = node_error_info
        msg_type = "text"
        message_orm = await save_message_and_update_redis(db, conversation_id, role, content, msg_type, None)

    elif node_info == "validation_sql_node":
        # 执行到校验sql节点
        # 操作：保存message信息（assistant，text），无元数据
        role = "assistant"
        content = node_error_info
        msg_type = "text"
        metadata_json = {
            "sql": state.get("generated_sql", "")
        }
        message_orm = await save_message_and_update_redis(db, conversation_id, role, content, msg_type, metadata_json)

    elif node_info == "confirmed_sql_node":
        # 执行到确认sql节点
        # 操作：保存message信息（assistant，sql_result），元数据有sql信息，但是其他为空
        role = "assistant"
        content = node_error_info
        msg_type = "sql_result"
        metadata_json = {
            "sql": state.get("confirmed_sql", "")
        }
        message_orm = await save_message_and_update_redis(db, conversation_id, role, content, msg_type, metadata_json)

    else:
        # 执行到sql执行节点之后，正常执行流程
        # 保存 AI 回复消息（sql_result 类型）
        conversation_id = state.get("conversation_id")
        role = "assistant"
        content = state.get("text_analysis", "") if state.get("query_status") == "success" else node_error_info
        msg_type = "sql_result"

        # 生成结果摘要（用于多轮对话的上下文）
        result_summary = generate_result_summary(
            state.get("query_columns", []),
            state.get("query_rows", []),
        )
        metadata_json = {
            "sql": state.get("confirmed_sql", ""),
            "chart_config": state.get("chart_config", {}),
            "text_analysis": state.get("text_analysis"),
            "result_summary": result_summary,
            "row_count": state.get("query_rows_count", 0),
            "query_columns": state.get("query_columns", []),
            "execution_time_ms": state.get("execution_time_ms", 0),
        }
        message_orm = await save_message_and_update_redis(db, conversation_id, role, content, msg_type, metadata_json)

        # 保存查询历史到 query_history 表
        query_history_data = {
            "conversation_id": message_orm.conversation_id,
            "message_id": message_orm.id,
            "sql_text": state.get("confirmed_sql", ""),
            "status": state.get("query_status"),
            "error_message": state.get("query_error"),
            "result_summary": result_summary,
            "row_count": state.get("query_rows_count"),
            "execution_time_ms": state.get("execution_time_ms")
        }
        await save_query_history(query_history_data, db)

    return {
        "result_saved": True,
        "message_id": message_orm.id
    }


