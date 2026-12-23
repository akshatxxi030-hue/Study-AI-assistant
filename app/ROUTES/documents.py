from fastapi import APIRouter, Depends, Query, Request, Response

from app.SCHEMAS.document_schemas import DocumentUpdate, DocumentResponse, DocumentListResponse
from app.SERVICES.auth_service import get_current_user
from app.SERVICES import document_service

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    request: Request,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    return await document_service.list_documents(current_user["_id"], skip, limit, request.app.state.db)


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    return await document_service.get_document(current_user["_id"], document_id, request.app.state.db)




@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: str, request: Request, current_user: dict = Depends(get_current_user)):
    await document_service.delete_document(current_user["_id"], document_id, request.app.state.db)
    return Response(status_code=204)
