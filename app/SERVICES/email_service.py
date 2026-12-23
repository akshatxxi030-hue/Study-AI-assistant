import logging

import resend

from app.CORE.config import settings

logger = logging.getLogger(__name__)

SUBJECTS = {
    "verify_email": "Verify your Study AI email",
    "reset_password": "Reset your Study AI password"
}


async def send_otp_email(email: str, otp: str, purpose: str) -> bool:
    resend.api_key = settings.RESEND_API_KEY

    try:
        await resend.Emails.send_async({
            "from": settings.EMAIL_FROM,
            "to": [email],
            "subject": SUBJECTS[purpose],
            "text": (
                f"Your code is {otp}. It expires in {settings.OTP_EXPIRE_MINUTES} minutes.\n"
                "If you did not request this, you can ignore this email."
            )
        })
        return True

    except Exception as e:
        # Log only the error type: never the OTP, API key or email body
        logger.error("Email delivery failed (%s): %s", purpose, type(e).__name__)
        return False
