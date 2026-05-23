from fastapi import APIRouter
from fastapi.params import Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.users import User
from app.schemas.chat import ChatRequest, ConfirmRequest
from app.schemas.conversations import ConversationCreate
from app.services import conversations
from app.utils.auth_util import get_current_user
from app.utils.response import response

router = APIRouter(prefix="/api/conversations", tags=["对话会话管理"])


@router.get("", description="获取当前用户的会话列表")
async def list_conversations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取当前用户的会话列表"""
    result = await conversations.list_conversations_service(db, current_user.id)
    return result


@router.post("", description="创建新对话")
async def create_conversations(
    data: ConversationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建新对话"""
    result = await conversations.create_conversations_service(db, current_user.id, data)
    return result


@router.get("/{id}", description="获取会话详情")
async def get_conversation(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取会话详情（含消息历史）"""
    result = await conversations.get_conversation_service(db, current_user.id, id)
    return result

@router.delete("/{id}", description="删除会话")
async def delete_conversation(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取会话详情（含消息历史）"""
    result = await conversations.delete_conversation_service(db, current_user.id, id)
    return result



@router.post("/{conversation_id}/chat", description="开启对话")
async def chat(
    conversation_id: int,
    data: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建新对话"""
    result = await conversations.chat_service(db, current_user.id, conversation_id, data)
    return result

@router.post("/{conversation_id}/resume", description="确认sql")
async def resume(
    conversation_id: int,
    data: ConfirmRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建新对话"""
    result = await conversations.resume_service(db, current_user.id, conversation_id, data)
    return result


