"""
生成sql整体流程状态
"""
from typing import TypedDict, Literal, Annotated, Optional


def messages_reducer(existing: list, new: list) -> list:
    """消息列表的合并策略：追加新消息，保留已有的"""
    return existing + new


class ConversationState(TypedDict, total=False):
    """LangGraph 工作流的全局状态

    每个节点函数接收这个状态字典，处理后返回需要更新的字段。
    LangGraph 会自动合并到全局状态中。
    """

    # --- 输入信息 ---
    conversation_id: int                # 当前对话 ID
    user_question: str                  # 用户当前的问题
    data_source_id: int                 # 用户选择的数据源 ID

    # ---- 重试控制 ----
    retry_count: int  # 当前重试次数（最多 1 次）
    last_error: str  # 上一次的错误信息

    # # --- 历史上下文 ---
    # history_messages: Annotated[list, messages_reducer]  # 历史对话消息（LangChain Message 格式）

    # --- 意图识别结果 ---
    intent: Literal["query_data", "chat"]  # 意图类型
    # intent_detail: Optional[str]        # 意图的补充说明

    # --- SQL 相关 ---
    # table_schemas: Optional[str]    # 数据源的表结构信息（格式化后的文本）
    # knowledge_context: Optional[str]          # 从 Milvus 检索到的知识库内容
    generated_sql: Optional[str]        # LLM 生成的 SQL
    sql_is_safe: Optional[bool]  # SQL 是否通过安全校验
    sql_error: Optional[str]  # SQL 错误信息（校验失败）

    # ---- 人机协同审批（M4 模块） ----
    confirmed_sql: Optional[str]        # 用户编辑后的 SQL（如果用户没编辑，等于 generated_sql）
    user_confirmed: bool  # 用户是否确认执行
    user_cancelled: bool  # 用户是否取消执行
    # confirm_timestamp: str  # 用户确认的时间戳

    # --- 执行结果 ---
    query_rows: Optional[list[dict]]        # 查询结果（字典列表）
    query_columns: Optional[list[str]]       # 查询结果的列名
    query_rows_count: Optional[int]  # 结果行数
    query_status: Optional[str]  # 执行状态  success=成功, error=失败, timeout=超时
    query_error: Optional[str]          # 执行错误信息（如果执行失败）
    execution_time_ms: Optional[int]    # 执行耗时

    # ---- 可视化和分析（M3 模块写入） ----
    chart_config: dict  # ECharts 图表配置
    text_analysis: str  # LLM 生成的文字分析

    # ---- 执行过程中的报错信息 ----
    node_info: str # 执行报错的节点
    node_error_info: str # 节点的报错信息

    # 保存查询记录是否成功
    message_id: int # AI回复响应
    result_saved: bool



