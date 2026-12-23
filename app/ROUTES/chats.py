from fastapi import APIRouter, Depends, Query, Request, Response

from app.SCHEMAS.chat_schemas import (
    ChatCreate, ChatUpdate, ChatResponse, ChatListResponse, ChatHistoryResponse
)
from app.SERVICES.auth_service import get_current_user
from app.SERVICES import chat_service

router = APIRouter(prefix="/chats", tags=["Chats"])


@router.post("", response_model=ChatResponse, status_code=201)
async def create_chat(data: ChatCreate, request: Request, current_user: dict = Depends(get_current_user)):
    return await chat_service.create_chat(current_user["_id"], data.title, request.app.state.db)


@router.get("", response_model=ChatListResponse)
async def list_chats(
    request: Request,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    return await chat_service.list_chats(current_user["_id"], skip, limit, request.app.state.db)


@router.get("/{chat_id}", response_model=ChatHistoryResponse)
async def get_chat(chat_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    return await chat_service.get_chat_history(
        current_user["_id"], chat_id, request.app.state.graph, request.app.state.db
    )



@router.delete("/{chat_id}", status_code=204)
async def delete_chat(chat_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    await chat_service.delete_chat(
        current_user["_id"], chat_id, request.app.state.graph, request.app.state.db
    )
    return Response(status_code=204)
