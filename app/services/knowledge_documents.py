import os

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.curd import knowledge_documents
from app.database import get_db, async_session
from app.schemas.knowledge_documents import DocumentResponse, DocumentUploadResponse
from app.utils import file_util, path_tool, milvus_util
from app.utils.response import response


async def process_document_background(document_id: int):
    """
    处理文档内容
    分块、向量化存储、更新文档状态
    :param document_id:   文档id
    :return:
    """
    async with async_session() as db:
        try:
            # 获取文档信息并更新状态
            data = {
                "status": "processing"
            }
            document = await knowledge_documents.update_knowledge_documents(document_id, data, db)

            # 读取文档内容并对对文档进行分块
            abs_path = path_tool.get_abs_path(document.file_path)
            context_chunks = await file_util.async_read_file_and_split(abs_path, document.file_type)

            # 对分块内容向量化并存储
            try:
                context_chunks_vectors = await milvus_util.async_generate_embeddings_batch(context_chunks, "document")

                context_chunk_vector_ids = await milvus_util.async_insert_embedding_knowledge(document_id,
                                                                                              context_chunks_vectors,
                                                                                              context_chunks)

                # 更新文档状态
                data = {
                    "status": "completed",
                    "chunk_count": len(context_chunks)
                }
                await knowledge_documents.update_knowledge_documents(document_id, data, db)
                await db.commit()

                return response(code=0, message="文档处理成功")

            except Exception as e:
                # 更新文档状态
                data = {
                    "status": "failed",
                    "error_message": str(e)
                }
                await knowledge_documents.update_knowledge_documents(document_id, data, db)
                await db.commit()

                return response(code=-1, message="文档处理失败")

        except Exception as e:
            await db.rollback()
            raise e
        finally:
            await db.close()


async def list_documents_service(db: AsyncSession):
    orm_obj_list = await knowledge_documents.get_knowledge_documents_list(db)

    if orm_obj_list:
        data = [
            DocumentResponse.model_validate(orm_obj)
            for orm_obj in orm_obj_list
        ]
        return response(code=0, message="获取知识库文档列表成功", data=data)
    else:
        return response(code=-1, message="无知识库文档")


async def upload_document_service(file: UploadFile, user_id: int, db: AsyncSession):
    """
    上传知识库文档
    :param file:
    :param user_id:
    :param db:
    :return:
    """
    # 校验文档是否合规（文档类型，大小）
    check_flag, message = file_util.validate_file(file.filename, file.size)
    if not check_flag:
        return response(code=-1, message=message)

    # 获取文档信息并保存文件到服务器
    save_flag, relative_path =  await file_util.async_save_file(file)
    if not save_flag:
        return response(code=-2, message="保存文件失败")

    # 保存文档信息到knowledge_documents表
    data = {
        "uploaded_by": user_id,
        "file_name": file.filename,
        "file_path": relative_path,
        "file_size": file.size,
        "file_type": file.filename.rsplit(".", 1)[-1].lower(), # 例：txt
        "status": "processing"
    }
    orm_obj = await knowledge_documents.create_knowledge_documents(data, db)

    # 返回结果
    return response(code=0, message="上传成功", data=DocumentUploadResponse.model_validate(orm_obj))


async def delete_document_service(doc_id: int, db: AsyncSession):
    """
    删除知识库文档
    :param doc_id:
    :param db:
    :return:
    """
    try:
        # 删除milvus记录数据
        await milvus_util.async_delete_embedding_knowledge(doc_id)

        # 删除文件
        doc_orm = await knowledge_documents.get_knowledge_documents_by_id(db, doc_id)
        file_util.delete_file(path_tool.get_abs_path(doc_orm.file_path))

        # 删除知识库文档记录
        await knowledge_documents.delete_knowledge_documents_by_id(doc_id, db)

        return response(code=0, message="删除成功")

    except Exception as e:
        return response(code=-1, message="删除失败，联系管理员")


async def reprocess_document_service(doc_id: int):
    try:
        # 删除milvus记录数据
        await milvus_util.async_delete_embedding_knowledge(doc_id)

        # 重新处理文档
        await process_document_background(doc_id)

        return response(code=0, message="重新处理文档成功")

    except Exception as e:
        return response(code=-1, message="重新处理文档失败，联系管理员")


async def search_document_info_service(query: str, top_n: int):
    """
    检索文档信息
    :param query: 检索内容
    :param top_n: 返回结果条数
    :return:
    """
    try:
        # 获取检索内容向量信息
        query_vector = await milvus_util.async_generate_embedding(query, "query")

        # 检索文档信息
        result = await milvus_util.async_search_embedding_knowledge(query_vector, top_n)

        # 组装检索内容
        if not result:
            return f"（知识库中未找到相关内容）"

        # result_list.append({
        #     "content": content,
        #     "doc_id": doc_id,
        #     "chunk_index": chunk_index,
        #     "similarity": round(distance, 2)  # 保留2位小数
        # })

        context_parts = []
        for index, item in enumerate(result):
            content = item.get("content", "")
            similarity = item.get("similarity", 0.0)

            context_part = f"[知识片段{index + 1}] （相关度：{similarity:.2f}）\n{content}"
            context_parts.append(context_part)

        return "\n\n".join(context_parts)

    except Exception as e:
        return f"（知识库中未找到相关内容）"
