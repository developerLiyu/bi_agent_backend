import os
from functools import lru_cache
from typing import Any, Coroutine, Union

from dotenv import load_dotenv
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
# ✅ 修复：正确导入最新版 LangChain 模块
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser, StrOutputParser

from app.config import settings

# 通义千问配置
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")
MODEL_NAME = settings.LLM_MODEL_NAME
BASE_URL = settings.LLM_BASE_URL
TEMPERATURE = settings.LLM_TEMPERATURE
MAX_TOKENS = settings.LLM_MAX_TOKENS


# 打印提示词内容
def print_prompt(prompt: Union[PromptTemplate, str]):
    """
    打印提示词内容
    支持 PromptTemplate 对象和字符串
    """
    print("=" * 22 + " Prompt " + "=" * 22)
    
    # 根据类型获取提示词内容
    if isinstance(prompt, PromptTemplate):
        # 如果是 PromptTemplate 对象，使用 template 属性
        prompt_content = prompt.template
    elif isinstance(prompt, str):
        # 如果已经是字符串，直接使用
        prompt_content = prompt
    else:
        # 其他类型，尝试转换为字符串
        prompt_content = str(prompt)
    
    print(f"Prompt:\n{prompt_content}")
    print("=" * 22 + " Prompt " + "=" * 22)
    return prompt


# 打印模型解析结果
def print_llm_response(response: AIMessage):
    print("=" * 22 + " LLM Response " + "=" * 22)
    print(f"LLM Response: {response.content}")
    print("=" * 22 + " LLM Response " + "=" * 22)
    return response


@lru_cache(maxsize=1)
def get_llm_instance():
    """
    获取LLM实例（单例模式）
    使用lru_cache确保只创建一个实例，避免重复初始化开销
    """
    return ChatOpenAI(
        model=MODEL_NAME,
        api_key=DASHSCOPE_API_KEY,
        base_url=BASE_URL,
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS
    )


def create_parse_chain(parser: StrOutputParser) -> any:
    """
    创建通用的LLM解析链
    :param parser: 字符串输出解析器
    :return: LangChain Runnable链
    """
    llm = get_llm_instance()

    chain = (
            RunnableLambda(print_prompt)
            | llm
            | RunnableLambda(print_llm_response)
            | parser
    )

    return chain

def create_parse_chain_for_visualization(parser: StrOutputParser) -> any:
    """
    创建针对可视化的LLM解析链
    :param parser: 字符串输出解析器
    :return: LangChain Runnable链
    """
    llm = ChatOpenAI(
        model=MODEL_NAME,
        api_key=DASHSCOPE_API_KEY,
        base_url=BASE_URL,
        temperature=0.3, # 分析可以有一点"创意性"
        max_tokens=MAX_TOKENS
    )

    chain = (
            RunnableLambda(print_prompt)
            | llm
            | RunnableLambda(print_llm_response)
            | parser
    )

    return chain




