import time
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request
from pymongo import ReturnDocument


async def check_rate_limit(db, key: str, limit: int, window_seconds: int):
    """Fixed-window counter stored in MongoDB."""
    window = int(time.time() // window_seconds)

    record = await db.rate_limits.find_one_and_update(
        {"_id": f"{key}:{window}"},
        {
            "$inc": {"count": 1},
            "$setOnInsert": {
                "expires_at": datetime.now(timezone.utc) + timedelta(seconds=window_seconds)
            }
        },
        upsert=True,
        return_document=ReturnDocument.AFTER
    )

    if record["count"] > limit:
        raise HTTPException(status_code=429, detail="Too many requests. Please try again later.")


async def limit_request(request: Request, action: str, email: str, per_ip: int, per_email: int, window_seconds: int):
    db = request.app.state.db
    ip = request.client.host if request.client else "unknown"

    await check_rate_limit(db, f"{action}:ip:{ip}", per_ip, window_seconds)
    await check_rate_limit(db, f"{action}:email:{email.lower()}", per_email, window_seconds)
