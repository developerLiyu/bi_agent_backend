from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, END
from langgraph.types import Command

from app.config import settings
from app.graph.checkpoint import get_checkpoint_redis_key_prefix, get_redis_checkpointer
from app.graph.nodes import validation_sql_node, confirmed_sql_node, sql_execution_node, generate_visualization_node, \
    analysis_user_intent_node, generate_sql_node, save_result_node
from app.graph.state import ConversationState
from app.graph.edges import route_by_intent, route_by_safety, route_by_confirmed


# 全局单例 MemorySaver（用于开发测试）
_memory_checkpointer = None

def get_memory_checkpointer() -> MemorySaver:
    """获取单例 MemorySaver"""
    global _memory_checkpointer
    if _memory_checkpointer is None:
        _memory_checkpointer = MemorySaver()
    return _memory_checkpointer

def build_chat_graph(conversation_id: int):
    """
    组装智能问答的 LangGraph 状态图
    conversation_id：会话ID
    """

    # 创建状态图，传入状态类型
    graph = StateGraph(ConversationState)

    # 添加节点：每个节点是一个函数，接收状态和config，返回状态更新
    graph.add_node("analysis_user_intent_node", analysis_user_intent_node)
    graph.add_node("generate_sql_node", generate_sql_node)
    graph.add_node("validation_sql_node", validation_sql_node)
    graph.add_node("confirmed_sql_node", confirmed_sql_node)
    graph.add_node("sql_execution_node", sql_execution_node)
    graph.add_node("generate_visualization_node", generate_visualization_node)
    graph.add_node("save_result_node", save_result_node)

    # 设置入口节点
    graph.set_entry_point("analysis_user_intent_node")

    # 条件边：根据意图分流
    graph.add_conditional_edges(
        "analysis_user_intent_node",
        route_by_intent,
        {
            "query_data": "generate_sql_node",
            "chat": "save_result_node",
        },
    )

    # 固定边：SQL 生成 → 安全校验
    graph.add_edge("generate_sql_node", "validation_sql_node")

    # 条件边：根据安全校验结果分流
    graph.add_conditional_edges(
        "validation_sql_node",
        route_by_safety,
        {
            "safe": "confirmed_sql_node",       # 安全 → 等待确认后执行
            "unsafe": "save_result_node",     # 不安全 → 告诉用户
        },
    )

    # 注意：confirmed_sql_node 节点会触发 interrupt
    # 用户确认后工作流恢复，继续执行后续节点

    # 条件边：
    # （1）确认后 → 执行 SQL节点
    # （2）取消 → 保存结果节点
    graph.add_conditional_edges(
        "confirmed_sql_node",
        route_by_confirmed,
        {
            "confirmed": "sql_execution_node",
            "unconfirmed": "save_result_node",
        },
    )

    # 固定边：执行完 → 生成可视化
    graph.add_edge("sql_execution_node", "generate_visualization_node")

    # 固定边：生成完可视化 → 保存结果
    graph.add_edge("generate_visualization_node", "save_result_node")

    # 固定边：保存完结果 → 结束
    graph.add_edge("save_result_node", END)

    # 编译图（使用redis存储检查点信息）
    checkpoint_redis_key_prefix = get_checkpoint_redis_key_prefix(conversation_id=conversation_id)
    checkpointer = get_redis_checkpointer(checkpoint_redis_key_prefix, settings.REDIS_CHECKPOINT_TTL_SECONDS)

    # # 使用内存存储检查点信息
    # checkpointer = get_memory_checkpointer()

    compiled_graph = graph.compile(
        checkpointer=checkpointer,
        # interrupt_before=["sql_execution_node"],  # 在执行sql节点 前中断，等用户确认
    )

    return compiled_graph


async def start_workflow(input_data: dict, config: dict) -> ConversationState:
    """
    启动工作流
    :param input_data: 初始装填
    :param config: 配置
    :return:
    """
    compiled_graph = build_chat_graph(conversation_id=input_data.get("conversation_id"))
    result = await compiled_graph.ainvoke(input=input_data, config=config)
    return result

async def resume_workflow(input_data: dict, config: dict) -> ConversationState:
    """
    恢复工作流
    :param input_data: 初始装填
    :param config: 配置
    :return:
    """
    compiled_graph = build_chat_graph(conversation_id=input_data.get("conversation_id"))
    result = await compiled_graph.ainvoke(input=Command(resume=input_data), config=config)
    return result



