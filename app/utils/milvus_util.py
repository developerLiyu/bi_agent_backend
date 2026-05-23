import os
import asyncio
import traceback
from concurrent.futures.thread import ThreadPoolExecutor
from typing import List
import httpx
from httpx import HTTPStatusError
from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType, utility, MilvusClient
from pymilvus.milvus_client import IndexParams
import dashscope

from app.config import settings

# self.LLM_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")
#         self.LLM_MODEL_NAME: str = os.getenv("LLM_MODEL_NAME", "qwen3.6-plus")
#         self.LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
#         self.LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.1"))
#         self.LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "4096"))
#         self.LLM_EMBEDDING_MODEL: str = os.getenv("LLM_EMBEDDING_MODEL", "text-embedding-v4")

# Milvus配置
MILVUS_HOST = settings.MILVUS_HOST
MILVUS_PORT = settings.MILVUS_PORT
MILVUS_DB_NAME = settings.MILVUS_DB_NAME
MILVUS_COLLECTION_NAME_KNOWLEDGE = settings.MILVUS_COLLECTION_NAME_KNOWLEDGE
MILVUS_COLLECTION_NAME_TABLE = settings.MILVUS_COLLECTION_NAME_TABLE

# 通义千问Embedding配置
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")
EMBEDDING_MODEL = settings.LLM_EMBEDDING_MODEL
EMBEDDING_DIM = 1024  # 固定1024维

# 创建全局线程池
executor = ThreadPoolExecutor(max_workers=5)


def init_milvus():
    """
    适配：pymilvus 2.6.11 官方最新 API（MilvusClient）
    功能：连接 → 数据库管理 → 集合/索引 → 加载（零报错）
    """
    try:
        # 1. 创建 MilvusClient 客户端（2.6.x 唯一标准写法）
        client = MilvusClient(
            uri=f"http://{MILVUS_HOST}:{MILVUS_PORT}"
        )
        print(f"✅ 云服务器 Milvus 连接成功")

        # 2. 数据库操作（2.6.x 官方标准 API）
        # 获取所有数据库列表
        db_list = client.list_databases()
        if MILVUS_DB_NAME not in db_list:
            # 创建自定义数据库
            client.create_database(MILVUS_DB_NAME)
            print(f"🆕 自动创建数据库：{MILVUS_DB_NAME}")
        else:
            print(f"✅ 数据库已存在：{MILVUS_DB_NAME}")

        # 切换到目标数据库（后续操作都在该库下）
        client.using_database(MILVUS_DB_NAME)
        print(f"✅ 已切换工作数据库：{MILVUS_DB_NAME}")

        # 3. 加载集合到内存（支持读写/检索）
        collections_to_load = [
            MILVUS_COLLECTION_NAME_KNOWLEDGE,
            MILVUS_COLLECTION_NAME_TABLE
        ]
        for collection_name in collections_to_load:
            try:
                if client.has_collection(collection_name=collection_name):
                    client.load_collection(collection_name=collection_name)
                    print(f"✅ 集合 [{collection_name}] 已加载到内存")
                else:
                    print(f"⚠️ 集合 [{collection_name}] 不存在，跳过加载")
            except Exception as e:
                print(f"❌ 加载集合 [{collection_name}] 失败: {str(e)}")

        print("\n🎉 Milvus 初始化全部完成！")
        return client

    # 完整异常捕获
    except Exception as e:
        print(f"\n❌ Milvus 初始化失败：{type(e).__name__}")
        print(f"❌ 错误信息：{str(e)}")
        print("="*60)
        traceback.print_exc()
        print("="*60)
        raise RuntimeError(f"Milvus 初始化异常：{str(e)}") from e



async def async_insert_embedding_table(data_source_id: int, embedding: List[float]) -> int:
    """异步插入向量到Milvus，返回自增主键ID"""
    try:
        # 获取当前异步事件循环
        loop = asyncio.get_running_loop()

        # 在线程池中初始化Milvus客户端（避免阻塞异步事件循环）
        client = await loop.run_in_executor(executor, init_milvus)

        print(f"获取客户端成功：{type(client)}")

        # 构造要插入的实体数据，包含简历ID和对应的向量嵌入
        entities = [
            {"data_source_id": data_source_id, "embedding": embedding}
        ]

        # 在线程池中执行向量插入操作
        insert_res = await loop.run_in_executor(
            executor,
            lambda: client.insert(collection_name=MILVUS_COLLECTION_NAME_TABLE, data=entities)
        )

        print(f"插入数据成功：{insert_res}")

        # 刷新集合，确保数据持久化到磁盘
        await loop.run_in_executor(
            executor,
            lambda: client.flush(collection_name=MILVUS_COLLECTION_NAME_TABLE)
        )

        print(f"刷新集合成功")

        # 检查是否有数据成功插入
        if not insert_res.get('insert_count', 0):
            raise RuntimeError("Milvus数据插入失败，未插入任何数据")

        # 返回Milvus自动生成的主键ID（第一条记录的ID）
        return insert_res.get('ids', [])[0]

    except Exception as e:
        # 捕获所有异常并包装为RuntimeError，保留原始堆栈信息
        raise RuntimeError(f"Milvus异步插入向量异常: {str(e)}") from e


async def async_insert_embedding_knowledge(doc_id: int, embeddings: List[List[float]], contents: List[str]) -> List[int]:
    """异步插入向量到Milvus，返回自增主键ID"""
    try:
        # 获取当前异步事件循环
        loop = asyncio.get_running_loop()

        # 在线程池中初始化Milvus客户端（避免阻塞异步事件循环）
        client = await loop.run_in_executor(executor, init_milvus)

        print(f"获取客户端成功：{type(client)}")

        # 构造要插入的实体数据，包含简历ID和对应的向量嵌入
        entities = [
            {"embedding": embedding, "content": content, "doc_id": doc_id, "chunk_index": chunk_index}
            for chunk_index, (embedding, content) in enumerate(zip(embeddings, contents))
        ]

        # 在线程池中执行向量插入操作
        insert_res = await loop.run_in_executor(
            executor,
            lambda: client.insert(collection_name=MILVUS_COLLECTION_NAME_KNOWLEDGE, data=entities)
        )

        print(f"插入数据成功：{insert_res}")

        # 刷新集合，确保数据持久化到磁盘
        await loop.run_in_executor(
            executor,
            lambda: client.flush(collection_name=MILVUS_COLLECTION_NAME_KNOWLEDGE)
        )

        print(f"刷新集合成功")

        # 检查是否有数据成功插入
        if not insert_res.get('insert_count', 0):
            raise RuntimeError("Milvus数据插入失败，未插入任何数据")

        # 返回Milvus自动生成的主键ID（第一条记录的ID）
        return insert_res.get('ids', [])

    except Exception as e:
        # 捕获所有异常并包装为RuntimeError，保留原始堆栈信息
        raise RuntimeError(f"Milvus异步插入向量异常: {str(e)}") from e



# async def async_upsert_embedding_table(milvus_id: int, data_source_id: int, embedding: List[float]) -> int:
#     """异步更新向量到Milvus，返回自增主键ID"""
#     try:
#         # 获取当前异步事件循环
#         loop = asyncio.get_running_loop()
#
#         # 在线程池中初始化Milvus客户端（避免阻塞异步事件循环）
#         client = await loop.run_in_executor(executor, init_milvus)
#
#         print(f"获取客户端成功：{type(client)}")
#
#         # 构造要插入的实体数据，包含简历ID和对应的向量嵌入
#         entities = [
#             {"id": milvus_id, "data_source_id": data_source_id, "embedding": embedding}
#         ]
#
#         # 在线程池中执行向量插入操作
#         upsert_res = await loop.run_in_executor(
#             executor,
#             lambda: client.upsert(collection_name=MILVUS_COLLECTION_NAME_TABLE, data=entities)
#         )
#
#         print(f"更新数据成功：{upsert_res}")
#
#         # 刷新集合，确保数据持久化到磁盘
#         await loop.run_in_executor(
#             executor,
#             lambda: client.flush(collection_name=MILVUS_COLLECTION_NAME_TABLE)
#         )
#
#         print(f"刷新集合成功")
#
#         # 检查总影响行数（插入数 + 更新数）
#         insert_count = upsert_res.get('insert_count', 0)
#         upsert_count = upsert_res.get('upsert_count', 0)
#         total_affected = insert_count + upsert_count
#
#         if not total_affected:
#             raise RuntimeError("Milvus数据upsert失败，未影响任何数据")
#
#         print(f"Upsert结果 - 插入: {insert_count}, 更新: {upsert_count}, 总影响: {total_affected}")
#
#         # 返回主键ID列表中的第一个ID
#         ids = upsert_res.get('ids', [])
#         if not ids:
#             raise RuntimeError("Milvus upsert成功但未返回ID")
#
#         return ids[0]
#
#     except Exception as e:
#         # 捕获所有异常并包装为RuntimeError，保留原始堆栈信息
#         raise RuntimeError(f"Milvus异步更新向量异常: {str(e)}") from e


# 删除集合中的符合条件的多条记录
async def async_delete_embedding_table(data_source_id: int) -> bool:
    """异步删除Milvus集合中的符合条件的多条记录，返回是否删除成功"""
    try:
        # 获取当前异步事件循环
        loop = asyncio.get_running_loop()

        # 在线程池中初始化Milvus客户端（避免阻塞异步事件循环）
        client = await loop.run_in_executor(executor, init_milvus)

        print(f"获取客户端成功：{type(client)}")

        # 构造删除条件表达式（通过主键ID删除）
        delete_expr = f"data_source_id == {data_source_id}"

        # 在线程池中执行删除操作
        delete_res = await loop.run_in_executor(
            executor,
            lambda: client.delete(collection_name=MILVUS_COLLECTION_NAME_TABLE, filter=delete_expr)
        )

        print(f"删除数据结果：{delete_res}")

        # 刷新集合，确保删除操作持久化到磁盘
        await loop.run_in_executor(
            executor,
            lambda: client.flush(collection_name=MILVUS_COLLECTION_NAME_TABLE)
        )

        print(f"刷新集合成功")

        # 检查删除计数
        delete_count = delete_res.get('delete_count', 0)

        if not delete_count:
            print(f"⚠️ 未找到data_source_id为 {data_source_id} 的记录")
            return False

        print(f"✅ 成功删除 {delete_count} 条记录")
        return True

    except Exception as e:
        # 捕获所有异常并包装为RuntimeError，保留原始堆栈信息
        raise RuntimeError(f"Milvus异步删除向量异常: {str(e)}") from e


# 删除集合中的符合条件的多条记录
async def async_delete_embedding_knowledge(doc_id: int) -> bool:
    """异步删除Milvus集合中的符合条件的多条记录，返回是否删除成功"""
    try:
        # 获取当前异步事件循环
        loop = asyncio.get_running_loop()

        # 在线程池中初始化Milvus客户端（避免阻塞异步事件循环）
        client = await loop.run_in_executor(executor, init_milvus)

        print(f"获取客户端成功：{type(client)}")

        # 构造删除条件表达式（通过主键ID删除）
        delete_expr = f"doc_id == {doc_id}"

        # 在线程池中执行删除操作
        delete_res = await loop.run_in_executor(
            executor,
            lambda: client.delete(collection_name=MILVUS_COLLECTION_NAME_KNOWLEDGE, filter=delete_expr)
        )

        print(f"删除数据结果：{delete_res}")

        # 刷新集合，确保删除操作持久化到磁盘
        await loop.run_in_executor(
            executor,
            lambda: client.flush(collection_name=MILVUS_COLLECTION_NAME_KNOWLEDGE)
        )

        print(f"刷新集合成功")

        # 检查删除计数
        delete_count = delete_res.get('delete_count', 0)

        if not delete_count:
            print(f"⚠️ 未找到doc_id为 {doc_id} 的记录")
            return False

        print(f"✅ 成功删除 {delete_count} 条记录")
        return True

    except Exception as e:
        # 捕获所有异常并包装为RuntimeError，保留原始堆栈信息
        raise RuntimeError(f"Milvus异步删除向量异常: {str(e)}") from e



# 搜索集合中的数据
async def async_search_embedding_table(yaoqiu_message_embedding: List[float], top_n: int = 10) -> List[dict]:
    """异步搜索Milvus集合中的相似向量

    Args:
        yaoqiu_message_embedding: 查询文本的向量嵌入
        top_n: 返回最相似的top_n条记录

    Returns:
        包含data_source_id和相似度值的列表，按相似度从大到小排序
        格式: [{"data_source_id": 1, "similarity": 0.95}, ...]
    """
    try:
        # 获取当前异步事件循环
        loop = asyncio.get_running_loop()

        # 在线程池中初始化Milvus客户端（避免阻塞异步事件循环）
        client = await loop.run_in_executor(executor, init_milvus)

        print(f"获取客户端成功：{type(client)}")

        # 构造搜索参数
        search_params = {
            "metric_type": "COSINE",  # 使用余弦相似度
            "params": {"nprobe": 16}  # IVF_FLAT索引的搜索参数
        }

        # 执行向量搜索
        search_results = await loop.run_in_executor(
            executor,
            lambda: client.search(
                collection_name=MILVUS_COLLECTION_NAME_TABLE,
                data=[yaoqiu_message_embedding],  # 查询向量列表
                anns_field="embedding",  # 向量字段名
                search_params=search_params,
                limit=top_n,  # 返回top_n条结果
                output_fields=["data_source_id"]  # 需要返回的字段
            )
        )

        print(f"搜索完成，返回结果数：{len(search_results)}")

        # 解析搜索结果
        result_list = []
        if search_results and len(search_results) > 0:
            # search_results[0] 是第一条查询向量的匹配结果
            hits = search_results[0]

            for hit in hits:
                data_source_id = hit.get('entity', {}).get('data_source_id')
                distance = hit.get('distance', 0.0)  # COSINE相似度范围[-1, 1]

                if data_source_id is not None:
                    result_list.append({
                        "data_source_id": data_source_id,
                        "similarity": round(distance, 2)  # 保留2位小数
                    })

        # 按相似度从大到小排序（Milvus默认已按distance降序返回，此处确保排序）
        result_list.sort(key=lambda x: x["similarity"], reverse=True)

        print(f"✅ 搜索成功，返回 {len(result_list)} 条结果")
        return result_list

    except Exception as e:
        # 捕获所有异常并包装为RuntimeError，保留原始堆栈信息
        raise RuntimeError(f"Milvus异步搜索向量异常: {str(e)}") from e


# 搜索集合中的数据
async def async_search_embedding_knowledge(yaoqiu_message_embedding: List[float], top_n: int = 10) -> List[dict]:
    """异步搜索Milvus集合中的相似向量

    Args:
        yaoqiu_message_embedding: 查询文本的向量嵌入
        top_n: 返回最相似的top_n条记录

    Returns:
        包含data_source_id和相似度值的列表，按相似度从大到小排序
        格式: [{"data_source_id": 1, "similarity": 0.95}, ...]
    """
    try:
        # 获取当前异步事件循环
        loop = asyncio.get_running_loop()

        # 在线程池中初始化Milvus客户端（避免阻塞异步事件循环）
        client = await loop.run_in_executor(executor, init_milvus)

        print(f"获取客户端成功：{type(client)}")

        # 构造搜索参数
        search_params = {
            "metric_type": "COSINE",  # 使用余弦相似度
            "params": {"nprobe": 16}  # IVF_FLAT索引的搜索参数
        }

        # 执行向量搜索
        search_results = await loop.run_in_executor(
            executor,
            lambda: client.search(
                collection_name=MILVUS_COLLECTION_NAME_KNOWLEDGE,
                data=[yaoqiu_message_embedding],  # 查询向量列表
                anns_field="embedding",  # 向量字段名
                search_params=search_params,
                limit=top_n,  # 返回top_n条结果
                output_fields=["content", "doc_id", "chunk_index"]  # 需要返回的字段
            )
        )

        print(f"搜索完成，返回结果数：{len(search_results)}")

        # 解析搜索结果
        result_list = []
        if search_results and len(search_results) > 0:
            # search_results[0] 是第一条查询向量的匹配结果
            hits = search_results[0]

            for hit in hits:
                content = hit.get('entity', {}).get('content')
                doc_id = hit.get('entity', {}).get('doc_id')
                chunk_index = hit.get('entity', {}).get('chunk_index')
                distance = hit.get('distance', 0.0)  # COSINE相似度范围[-1, 1]

                if content is not None and distance > 0.5:
                    result_list.append({
                        "content": content,
                        "doc_id": doc_id,
                        "chunk_index": chunk_index,
                        "similarity": round(distance, 2)  # 保留2位小数
                    })

        # 按相似度从大到小排序（Milvus默认已按distance降序返回，此处确保排序）
        result_list.sort(key=lambda x: x["similarity"], reverse=True)

        print(f"✅ 搜索成功，返回 {len(result_list)} 条结果")
        return result_list

    except Exception as e:
        # 捕获所有异常并包装为RuntimeError，保留原始堆栈信息
        raise RuntimeError(f"Milvus异步搜索向量异常: {str(e)}") from e



async def async_generate_embedding(text: str, text_type: str) -> List[float]:
    """
    异步调用通义千问Embedding生成1024维向量（已修复）

    :param text: 要向量化的文本
    :param text_type: 向量文本类型
    （1）query：查询文本类型，专为“提问”和“查找”进行优化
    （2）document：文档文本，专为“被匹配”进行优化
    :return:
    """
    # 空文本直接返回零向量
    if not text or not text.strip():
        return [0.0] * EMBEDDING_DIM

    # 通义千问官方Embedding接口地址
    url = "https://dashscope.aliyuncs.com/api/v1/services/embeddings/text-embedding/text-embedding"
    headers = {
        "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
        "Content-Type": "application/json"
    }

    # ===================== 核心修复1：修正请求体JSON格式 =====================
    # 原错误写法：data = {"input": text, "model": EMBEDDING_MODEL}
    # 正确格式：input为{"texts": [文本]}，必须传text_type
    data = {
        "model": EMBEDDING_MODEL,
        "input": {
            "texts": [text.strip()]  # texts为数组，支持批量，此处单文本
        },
        # ===================== 核心修复2：补充必选参数text_type =====================
        "text_type": text_type
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(url, headers=headers, json=data)
            # 捕获HTTP状态码错误（4xx/5xx）
            resp.raise_for_status()
            result = resp.json()

            # ===================== 修复3：校验API业务错误 =====================
            if result.get("code") not in (200, None):
                raise ValueError(f"API错误：{result.get('message')}，请求ID：{result.get('request_id')}")

            # ===================== 修复4：健壮提取向量，避免索引异常 =====================
            embeddings = result.get("output", {}).get("embeddings", [])
            return embeddings[0].get("embedding", [0.0] * EMBEDDING_DIM) if embeddings else [0.0] * EMBEDDING_DIM

    # ===================== 修复5：完善异常捕获 =====================
    except HTTPStatusError as e:
        print(f"HTTP请求失败：{e.response.status_code}，响应：{e.response.text}")
        return [0.0] * EMBEDDING_DIM
    except Exception as e:
        print(f"向量生成异常：{str(e)}")
        return [0.0] * EMBEDDING_DIM



# =======================原生方式（发送异步请求）生成批量向量=======================
# async def async_generate_embeddings_batch(texts: List[str], text_type: str) -> List[List[float]]:
#     """
#     异步批量调用通义千问Embedding生成1024维向量
#
#     :param texts: 要向量化的文本列表
#     :param text_type: 向量文本类型
#     （1）query：查询文本类型，专为"提问"和"查找"进行优化
#     （2）document：文档文本，专为"被匹配"进行优化
#     :return: 二维向量列表，每个元素是对应文本的1024维向量，与输入texts严格一一对应
#     """
#     # 处理空列表情况
#     if not texts:
#         return []
#
#     # 通义千问官方Embedding接口地址
#     url = "https://dashscope.aliyuncs.com/api/v1/services/embeddings/text-embedding/text-embedding"
#     headers = {
#         "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
#         "Content-Type": "application/json"
#     }
#
#     # 初始化结果列表，所有位置默认为零向量
#     result_embeddings = [[0.0] * EMBEDDING_DIM for _ in range(len(texts))]
#
#     # 收集需要生成向量的有效文本及其索引
#     valid_text_indices = []
#     valid_texts = []
#
#     for idx, text in enumerate(texts):
#         if text and text.strip():
#             valid_text_indices.append(idx)
#             valid_texts.append(text.strip())
#
#     # 如果没有有效文本，直接返回全零向量列表
#     if not valid_texts:
#         return result_embeddings
#
#     try:
#         # 构造批量请求数据（只包含有效文本）
#         data = {
#             "model": EMBEDDING_MODEL,
#             "input": {
#                 "texts": valid_texts
#             },
#             "text_type": text_type
#         }
#
#         async with httpx.AsyncClient(timeout=60) as client:
#             resp = await client.post(url, headers=headers, json=data)
#             # 捕获HTTP状态码错误（4xx/5xx）
#             resp.raise_for_status()
#             result = resp.json()
#
#             # 校验API业务错误
#             if result.get("code") not in (200, None):
#                 raise ValueError(f"API错误：{result.get('message')}，请求ID：{result.get('request_id')}")
#
#             # 提取批量生成的向量
#             embeddings = result.get("output", {}).get("embeddings", [])
#
#             # 将向量填充到对应的原始索引位置
#             for i, embedding_obj in enumerate(embeddings):
#                 if i < len(valid_text_indices):
#                     original_idx = valid_text_indices[i]
#                     embedding = embedding_obj.get("embedding", [0.0] * EMBEDDING_DIM)
#                     result_embeddings[original_idx] = embedding
#
#             return result_embeddings
#
#     except HTTPStatusError as e:
#         print(f"HTTP请求失败：{e.response.status_code}，响应：{e.response.text}")
#         # 返回全零向量列表
#         return result_embeddings
#     except Exception as e:
#         print(f"批量向量生成异常：{str(e)}")
#         # 返回全零向量列表
#         return result_embeddings
# =======================原生方式（发送异步请求）生成批量向量=======================


async def async_generate_embeddings_batch(texts: List[str], text_type: str) -> List[List[float]]:
    """
    异步批量调用通义千问Embedding生成1024维向量

    :param texts: 要向量化的文本列表
    :param text_type: 向量文本类型
    （1）query：查询文本类型，专为"提问"和"查找"进行优化
    （2）document：文档文本，专为"被匹配"进行优化
    :return: 二维向量列表，每个元素是对应文本的1024维向量，与输入texts严格一一对应
    """
    try:
        resp = dashscope.TextEmbedding.call(
            model=settings.LLM_EMBEDDING_MODEL,
            input=texts,
            text_type=text_type,
            dimension=1024
        )
        embeddings = [item['embedding'] for item in resp.output['embeddings']]
        return embeddings
    except Exception as e:
        raise ValueError(f"向量生成异常：{str(e)}")




