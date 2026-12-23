from fastapi import APIRouter, BackgroundTasks, Request, HTTPException
from fastapi import Depends
from app.SCHEMAS.auth_schemas import (
    RegisterSchema, LoginSchema, ForgotPassswordSchema, ResetPasswordSchema,
    EmailSchema, VerifyEmailSchema, RefreshSchema, ChangePasswordSchema
)
from app.SERVICES.auth_service import (
    register_user, login_user, get_current_user, rotate_refresh_token,
    logout_user, set_password, change_password
)
from app.SERVICES.otp_service import send_otp, consume_otp
from app.DEPENDENCIES.rate_limit import limit_request, check_rate_limit


router = APIRouter(prefix="/auth", tags=["Authentication"])

INVALID_OTP = "Invalid or expired code"


async def send_otp_if(email: str, purpose: str, db, verified_only: bool):
    """Send only to a matching account. Runs after the response is sent."""
    user = await db.users.find_one({"email": email})

    if user and (verified_only or not user.get("is_verified")):
        await send_otp(email, purpose, db)


@router.post("/register")
async def register(data: RegisterSchema, request: Request):

    await limit_request(request, "register", data.email, per_ip=10, per_email=3, window_seconds=3600)
    db = request.app.state.db

    try:
        result = await register_user(data, db)

    except ValueError as e:
        raise HTTPException(
            status_code=409,
            detail=str(e)
        )

    sent = await send_otp(result.email, "verify_email", db)

    return {
        **result.model_dump(),
        "message": "Verification code sent" if sent
        else "Account created, but the email could not be sent. Use resend verification."
    }


@router.post("/verify-email")
async def verify_email(data: VerifyEmailSchema, request: Request):
    await limit_request(request, "verify", data.email, per_ip=30, per_email=10, window_seconds=900)
    db = request.app.state.db
    email = data.email.lower()

    if not await consume_otp(email, data.otp, "verify_email", db):
        raise HTTPException(status_code=400, detail=INVALID_OTP)

    await db.users.update_one({"email": email}, {"$set": {"is_verified": True}})
    return {"message": "Email verified. You can now log in."}


@router.post("/resend-verification")
async def resend_verification(data: EmailSchema, request: Request, tasks: BackgroundTasks):
    await limit_request(request, "resend", data.email, per_ip=10, per_email=5, window_seconds=3600)
    tasks.add_task(send_otp_if, data.email.lower(), "verify_email", request.app.state.db, False)
    return {"message": "If the account needs verification, a code has been sent."}


@router.post("/login")
async def login(data:LoginSchema,request:Request):
    await limit_request(request, "login", data.email, per_ip=30, per_email=10, window_seconds=900)
    db= request.app.state.db

    try:
        result= await login_user(data, db)
        return result

    except ValueError as e:
        raise HTTPException(
            status_code=401,
            detail=str(e)
        )

    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))


@router.post("/forgot-password")
async def forgot_password(data: ForgotPassswordSchema, request: Request, tasks: BackgroundTasks):
    await limit_request(request, "forgot", data.email, per_ip=10, per_email=5, window_seconds=3600)
    # Same response and timing whether or not the email is registered
    tasks.add_task(send_otp_if, data.email.lower(), "reset_password", request.app.state.db, True)
    return {"message": "If that email is registered, a code has been sent."}


@router.post("/reset-password")
async def reset_password(data: ResetPasswordSchema, request: Request):
    await limit_request(request, "reset", data.email, per_ip=30, per_email=10, window_seconds=900)
    db = request.app.state.db
    email = data.email.lower()

    if not await consume_otp(email, data.otp, "reset_password", db):
        raise HTTPException(status_code=400, detail=INVALID_OTP)

    user = await db.users.find_one({"email": email})

    if not user:
        raise HTTPException(status_code=400, detail=INVALID_OTP)

    await set_password(user["_id"], data.new_password, db)
    # Receiving the code also proves the user owns the email
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"is_verified": True}})
    return {"message": "Password reset. Please log in again."}


@router.post("/refresh")
async def refresh(data: RefreshSchema, request: Request):
    return await rotate_refresh_token(data.refresh_token, request.app.state.db)


@router.post("/logout")
async def logout(data: RefreshSchema, request: Request, current_user: dict = Depends(get_current_user)):
    await logout_user(data.refresh_token, current_user["_id"], request.app.state.db)
    return {"message": "Logged out"}


@router.post("/change-password")
async def change_password_route(data: ChangePasswordSchema, request: Request, current_user: dict = Depends(get_current_user)):
    db = request.app.state.db
    await check_rate_limit(db, f"change-password:{current_user['_id']}", 5, 900)
    await change_password(current_user, data.current_password, data.new_password, db)
    return {"message": "Password changed. Please log in again."}


@router.get("/profile")
async def profile(current_user: dict = Depends(get_current_user)):

    return {
        "email": current_user["email"],
        "full_name": current_user["full_name"]
    }
