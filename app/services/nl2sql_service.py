import re
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.prompts.fewshot_examples import select_fewshot_examples
from app.services import table_metadata
from app.services.knowledge_documents import search_document_info_service
from app.utils.chat_utils import get_context_from_redis
from app.utils.llm_util import create_parse_chain


async def get_table_schema_text(data_source_id: int, db: AsyncSession) -> str:
    """获取表结构信息"""
    return await table_metadata.get_table_schema_text(data_source_id, db)



async def get_rag_context(user_question: str) -> str:
    """获取 RAG 上下文"""
    return await search_document_info_service(user_question, top_n=5)



def get_fewshot_examples_context(user_question: str, max_examples: int = settings.MAX_EXAMPLE_COUNT) -> str:
    """获取 Few-shot 示例信息"""
    return select_fewshot_examples(user_question, max_examples=max_examples)



def format_history_context(messages: list[dict]) -> str:
    """
    将 Redis 中的历史消息格式化为 LLM 可读的文本
    """
    if not messages:
        return "（这是本次对话的第一轮）"

    context_text = ""
    for msg in messages:
        role = "用户" if msg["role"] == "user" else "AI"
        content = msg["content"]
        if msg.get("msg_type") == "sql_confirm" and msg.get("sql"):
            content += f"\n[生成的SQL]: {msg['sql']}"
        if msg.get("msg_type") == "sql_result" and msg.get("result_summary"):
            content += f"\n[查询结果摘要]: {msg['result_summary']}"
        context_text += f"{role}: {content}\n\n"

    return context_text



async def get_history_context(conversation_id: int, db: AsyncSession) -> str:
    """获取 Redis 中的历史消息信息（格式化之后的）"""
    message_list = await get_context_from_redis(conversation_id, db)
    return format_history_context(message_list)



def extract_sql_from_llm_response(text: str) -> str:
    """从 LLM 回复中提取 SQL 文本

    LLM 可能返回的格式：
    - ```sql ... ```
    - ``` ... ```
    - 直接返回 SQL 文本
    """
    # 尝试提取 sql 代码块
    pattern = r"```sql\s*\n?(.*?)\n?\s*```"
    match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()

    # 尝试提取普通代码块
    pattern = r"```\s*\n?(.*?)\n?\s*```"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return match.group(1).strip()

    # 如果没有代码块，直接返回原文（可能是纯 SQL）
    stripped = text.strip()
    if stripped.upper().startswith("SELECT"):
        return stripped

    return ""


def postprocess_sql(sql: str) -> str:
    """SQL 后处理：追加 LIMIT、去掉分号、清理格式

    Args:
        sql: LLM 生成的原始 SQL

    Returns:
        处理后的 SQL
    """
    sql = sql.strip()

    # 去掉末尾分号
    sql = sql.rstrip(";").strip()

    # 如果 SQL 中没有 LIMIT，追加 LIMIT 1000
    if not re.search(r"\bLIMIT\b", sql, re.IGNORECASE):
        sql = sql + f"\nLIMIT {settings.SQL_MAX_ROWS}"

    # 去掉多余的空白
    sql = re.sub(r"\n{3,}", "\n\n", sql)

    return sql


async def generate_sql_user_llm(
    prompt: PromptTemplate,
) -> str:
    """
    调用大模型生成sql
    逻辑：Prompt → 调用 LLM → 提取 SQL → 后处理

    Returns:
        生成的sql
    """

    # 1.创建执行链
    chain = create_parse_chain(StrOutputParser())

    # 2.执行链
    llm_response = await chain.ainvoke(prompt)

    # 3.提取sql
    generated_sql = extract_sql_from_llm_response(llm_response)

    # 4. 后处理
    if generated_sql:
        generated_sql = postprocess_sql(generated_sql)

    return generated_sql


