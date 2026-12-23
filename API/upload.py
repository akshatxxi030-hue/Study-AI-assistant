from fastapi import APIRouter, UploadFile, File, Depends, Request
from app.SCHEMAS.document_schemas import DocumentResponse
from app.SERVICES.auth_service import get_current_user
from app.SERVICES.document_service import upload_document
from app.DEPENDENCIES.rate_limit import check_rate_limit

router = APIRouter()

@router.post("/upload-pdf", status_code=201)
async def upload_pdf(request: Request, file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    db = request.app.state.db
    await check_rate_limit(db, f"upload:{current_user['_id']}", 20, 3600)   # 20 uploads per hour

    document = await upload_document(current_user["_id"], file, db)

    # "filename" and "status" keep the current frontend working
    return {"filename": document["filename"], "status": "uploaded", "document": DocumentResponse.model_validate(document)}
