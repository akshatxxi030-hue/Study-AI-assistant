from pymongo.errors import DuplicateKeyError

from app.CORE.security import hash_password,verify_password,create_access_token
from app.MODELS.user import create_user_document
from app.SCHEMAS.auth_schemas import RegisterSchema, UserResponse, LoginSchema

import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.CORE.config import settings
from app.CORE.security import verify_access_token, hash_token

security = HTTPBearer(auto_error=False)


async def register_user(data: RegisterSchema, db):

    email = data.email.lower().strip()

    # 1. Check whether email already exists
    existing_user = await db.users.find_one({
        "email": email
    })

    if existing_user:
        raise ValueError("Email already registered")

    # 2. Hash the password
    hashed_password = hash_password(data.password)

    # 3. Create user document
    user_document = create_user_document(
        full_name=data.full_name,
        email=email,
        hashed_password=hashed_password
    )

    # 4. Insert into MongoDB
    try:
        await db.users.insert_one(user_document)

    except DuplicateKeyError:
        raise ValueError("Email already registered")

    # 5. Return safe user information
    return UserResponse(
        user_id=user_document["_id"],
        full_name=user_document["full_name"],
        email=user_document["email"],
        is_verified=user_document["is_verified"]
    )


async def login_user(data, db):

    # 1. Find user using email
    email = data.email.lower().strip()

    user = await db.users.find_one({
        "email": email
    })

    # 2. Check whether user exists
    if not user:
        raise ValueError("Invalid email or password")

    # 3. Verify entered password against stored hash
    is_valid = verify_password(
        data.password,
        user["hashed_password"]
    )

    if not is_valid:
        raise ValueError("Invalid email or password")

    # Checked after the password, so it reveals nothing to someone guessing emails
    if not user.get("is_verified"):
        raise PermissionError("Please verify your email before logging in")

    return {
    **await issue_tokens(user["_id"], db),
    "user": {
        "user_id": user["_id"],
        "email": user["email"],
        "full_name": user["full_name"]
    }
}


async def issue_tokens(user_id: str, db):
    refresh_token = secrets.token_urlsafe(48)
    now = datetime.now(timezone.utc)

    await db.refresh_tokens.insert_one({
        "_id": hash_token(refresh_token),
        "user_id": user_id,
        "created_at": now,
        "expires_at": now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    })

    return {
        "access_token": create_access_token(user_id),
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


async def rotate_refresh_token(refresh_token: str, db):
    # Find and delete in one atomic step, so a token can only be used once
    stored = await db.refresh_tokens.find_one_and_delete({
        "_id": hash_token(refresh_token),
        "expires_at": {"$gt": datetime.now(timezone.utc)}
    })

    if not stored:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    return await issue_tokens(stored["user_id"], db)


async def logout_user(refresh_token: str, user_id: str, db):
    # user_id in the filter means nobody can revoke another user's token
    await db.refresh_tokens.delete_one({"_id": hash_token(refresh_token), "user_id": user_id})


async def set_password(user_id: str, new_password: str, db):
    await db.users.update_one(
        {"_id": user_id},
        {"$set": {
            "hashed_password": hash_password(new_password),
            "updated_at": datetime.now(timezone.utc)
        }}
    )
    await db.refresh_tokens.delete_many({"user_id": user_id})


async def change_password(user: dict, current_password: str, new_password: str, db):
    if not verify_password(current_password, user["hashed_password"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    if current_password == new_password:
        raise HTTPException(status_code=400, detail="New password must be different")

    await set_password(user["_id"], new_password, db)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated", headers={"WWW-Authenticate": "Bearer"})

    user_id = verify_access_token(credentials.credentials)

    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})

    db = request.app.state.db
    user = await db.users.find_one({"_id": user_id})

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user
