from datetime import datetime, timezone
from uuid import uuid4


def create_document_record(user_id: str, filename: str, size_bytes: int):
    now = datetime.now(timezone.utc)
    return {
        "_id": str(uuid4()),
        "user_id": user_id,
        "filename": filename,            # display name, can be renamed
        "file_type": "pdf",
        "size_bytes": size_bytes,
        "status": "processing",          # processing -> ready | failed
        "chunk_count": 0,                # needed to rebuild the Pinecone vector ids
        "created_at": now,
        "updated_at": now
    }
