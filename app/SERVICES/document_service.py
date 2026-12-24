import os
import tempfile
from datetime import datetime, timezone

from fastapi import HTTPException
from fastapi.concurrency import run_in_threadpool
from pymongo import DESCENDING, ReturnDocument

from app.CORE.config import settings
from app.MODELS.document import create_document_record
from INGESTIONS.loader import pdf_loader
from INGESTIONS.splitter import split_text
from INGESTIONS.vector_store import store_embeddings, delete_vectors


def load_chunks(path: str, filename: str):
    pages = pdf_loader(path)
    for page in pages:
        page.metadata["source"] = filename
    return [chunk for chunk in split_text(pages) if chunk.page_content.strip()]


async def upload_document(user_id: str, file, db):
    filename = os.path.basename(file.filename or "")
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    content = await file.read()
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="File is not a valid PDF")
    if len(content) > settings.UPLOAD_MAX_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File is larger than {settings.UPLOAD_MAX_MB} MB")

    record = create_document_record(user_id, filename, len(content))
    await db.documents.insert_one(record)

    # Temporary file for the PDF loader (never built from the user's filename)
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temp:
        temp.write(content)

    chunk_count = 0
    try:
        chunks = await run_in_threadpool(load_chunks, temp.name, filename)
        if not chunks:
            await set_status(record["_id"], "failed", 0, db)
            raise HTTPException(status_code=422, detail="No readable text found in the PDF")

        # Save the chunk count first, so a half-finished upload can still be deleted cleanly
        chunk_count = len(chunks)
        await set_status(record["_id"], "processing", chunk_count, db)
        await run_in_threadpool(store_embeddings, chunks, user_id, record["_id"])
        return await set_status(record["_id"], "ready", chunk_count, db)

    except HTTPException:
        raise
    
    except Exception:
        import traceback; traceback.print_exc()
        await set_status(record["_id"], "failed", chunk_count, db)
        raise HTTPException(status_code=500, detail="Document processing failed")
    finally:
        os.remove(temp.name)


async def set_status(document_id: str, status: str, chunk_count: int, db):
    return await db.documents.find_one_and_update(
        {"_id": document_id},
        {"$set": {"status": status, "chunk_count": chunk_count, "updated_at": datetime.now(timezone.utc)}},
        return_document=ReturnDocument.AFTER
    )


async def list_documents(user_id: str, skip: int, limit: int, db):
    cursor = db.documents.find({"user_id": user_id}).sort("created_at", DESCENDING).skip(skip).limit(limit)
    items = await cursor.to_list(length=limit)
    total = await db.documents.count_documents({"user_id": user_id})
    return {"items": items, "total": total}


async def get_document(user_id: str, document_id: str, db):
    # user_id is part of the query, so another user's document looks like it does not exist
    document = await db.documents.find_one({"_id": document_id, "user_id": user_id})
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


async def rename_document(user_id: str, document_id: str, filename: str, db):
    # Only the display name changes, so nothing is re-embedded
    document = await db.documents.find_one_and_update(
        {"_id": document_id, "user_id": user_id},
        {"$set": {"filename": filename, "updated_at": datetime.now(timezone.utc)}},
        return_document=ReturnDocument.AFTER
    )
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


async def delete_document(user_id: str, document_id: str, db):
    document = await get_document(user_id, document_id, db)

    # Pinecone first. If it fails, the record stays and the user can try again.
    await run_in_threadpool(delete_vectors, user_id, document_id, document["chunk_count"])
    await db.documents.delete_one({"_id": document_id, "user_id": user_id})
