from pydantic import BaseModel
from typing import Optional

class ChatRequest(BaseModel):
    """用户发送消息请求"""
    user_question: str
    # conversation_id: int # 在路径请求参数中
    data_source_id: int
    retry_count: int # 重试次数

class ConfirmRequest(BaseModel):
    """用户确认/编辑 SQL 的请求"""
    # conversation_id: int # 在路径请求参数中
    data_source_id: int
    user_confirmed: bool # 用户确认执行
    user_cancelled: bool # 用户取消执行
    confirmed_sql: Optional[str] # 确认执行的 SQL

class ChatResponse(BaseModel):
    """AI 回复响应（多种类型）"""
    message_id: int
    msg_type: str       # "sql_confirm" | "sql_result" | "error" | "text"
    content: str         # AI 回复的文字内容
    sql: Optional[str] = None                  # 生成的 SQL（sql_confirm 时有）
    query_rows: Optional[list] = None  # 查询结果（sql_result 时有）
    query_columns: Optional[list] = None        # 查询列（sql_result 时有）
    row_count: Optional[int] = None        # 结果行数（sql_result 时有）
    chart_config: Optional[dict] = None        # 图表配置（sql_result 时有）
    text_analysis: Optional[str] = None        # 文字分析（sql_result 时有）
    result_summary: Optional[str] = None        # 结果摘要: 列名+前5行+总行数（sql_result 时有）