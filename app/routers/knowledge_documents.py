import json

from fastapi import APIRouter, UploadFile, File, BackgroundTasks
from fastapi.params import Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.users import User
from app.services import knowledge_documents
from app.utils.auth_util import get_current_user
from app.utils.response import response

router = APIRouter(prefix="/api/knowledge", tags=["知识库管理"])


@router.get("/documents", description="获取知识库文档列表")
async def list_documents(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取知识库文档列表"""
    if current_user.username != "admin":
        response(code=-1, message="获取知识库文档列表失败，权限不足")

    return await knowledge_documents.list_documents_service(db)

@router.post("/documents/upload", description="上传知识库文档")
async def upload_document(
    backgrount_tasks: BackgroundTasks = None,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """上传知识库文档"""
    if current_user.username != "admin":
        response(code=-1, message="上传知识库文档失败，权限不足")

    result = await knowledge_documents.upload_document_service(file, current_user.id, db)

    if result.body:
        response_data = json.loads(result.body)

        if backgrount_tasks and response_data.get("code") == 0:
            # 开启后台任务，异步处理文档（对文档进行分块，保存到向量中）
            document_id = response_data.get("data").get("id")

            backgrount_tasks.add_task(
                knowledge_documents.process_document_background,
                document_id=document_id
            )

    return result



@router.delete("/documents/{id}", description="删除知识库文档")
async def delete_document(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除知识库文档"""
    if current_user.username != "admin":
        response(code=-1, message="删除知识库文档失败，权限不足")

    result = await knowledge_documents.delete_document_service(id, db)

    return result

@router.post("/documents/{id}/reprocess", description="重新处理文档")
async def reprocess_document(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """重新处理文档"""
    if current_user.username != "admin":
        response(code=-1, message="重新处理文档失败，权限不足")

    result = await knowledge_documents.reprocess_document_service(id)

    return result


@router.get("/documents/search", description="检索文档信息")
async def search_document_info(
    query: str = Query(..., description="检索信息"),
    top_n: int = Query(5, description="返回结果数量"),
):
    """检索文档信息"""

    result = await knowledge_documents.search_document_info_service(query, top_n)

    print(result)


    return result



