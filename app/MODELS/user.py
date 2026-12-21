from datetime import datetime, timezone
from uuid import uuid4

def create_user_document(
    full_name: str,
    email: str,
    hashed_password: str
):
    return {
        "_id": str(uuid4()),
        "full_name": full_name,
        "email": email,
        "hashed_password": hashed_password,
        "is_verified": False,
        "created_at": datetime.now(timezone.utc)
    }