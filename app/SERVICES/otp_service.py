import hmac
from datetime import datetime, timedelta, timezone

from pymongo.errors import DuplicateKeyError

from app.CORE.config import settings
from app.CORE.security import generate_otp, hash_otp
from app.SERVICES.email_service import send_otp_email


async def send_otp(email: str, purpose: str, db) -> bool:
    """Create and email a new OTP. Does nothing during the resend cooldown."""
    now = datetime.now(timezone.utc)
    cooldown_start = now - timedelta(seconds=settings.OTP_RESEND_COOLDOWN_SECONDS)
    otp_id = f"{purpose}:{email}"
    otp = generate_otp()

    try:
        # Matches only if the cooldown has passed. If it has not, the upsert
        # tries to insert the same _id and fails with DuplicateKeyError.
        await db.otps.update_one(
            {"_id": otp_id, "last_sent_at": {"$lte": cooldown_start}},
            {"$set": {
                "otp_hash": hash_otp(otp),
                "attempts": 0,
                "last_sent_at": now,
                "expires_at": now + timedelta(minutes=settings.OTP_EXPIRE_MINUTES)
            }},
            upsert=True
        )
    except DuplicateKeyError:
        return False

    sent = await send_otp_email(email, otp, purpose)

    if not sent:
        # Remove the unusable code so the user can retry immediately
        await db.otps.delete_one({"_id": otp_id, "otp_hash": hash_otp(otp)})

    return sent


async def consume_otp(email: str, otp: str, purpose: str, db) -> bool:
    """Return True once for a correct, unexpired OTP."""
    otp_id = f"{purpose}:{email}"

    # Count the attempt before comparing, so parallel guesses cannot skip the limit
    record = await db.otps.find_one_and_update(
        {
            "_id": otp_id,
            "attempts": {"$lt": settings.OTP_MAX_ATTEMPTS},
            "expires_at": {"$gt": datetime.now(timezone.utc)}
        },
        {"$inc": {"attempts": 1}}
    )

    if not record or not hmac.compare_digest(record["otp_hash"], hash_otp(otp)):
        return False

    result = await db.otps.delete_one({"_id": otp_id, "otp_hash": record["otp_hash"]})
    return result.deleted_count == 1
