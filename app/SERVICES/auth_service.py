from pymongo.errors import DuplicateKeyError

from app.CORE.security import hash_password,verify_password,create_access_token
from app.MODELS.user import create_user_document
from app.SCHEMAS.auth_schemas import RegisterSchema, UserResponse, LoginSchema

from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

security = HTTPBearer()

from app.CORE.security import verify_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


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


    access_token = create_access_token(user["_id"])

    return {
    "access_token": access_token,
    "token_type": "bearer",
    "user": {
        "user_id": user["_id"],
        "email": user["email"],
        "full_name": user["full_name"]
    }
}
    





async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials

    user_id = verify_access_token(token)

    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    db = request.app.state.db
    user = await db.users.find_one({"_id": user_id})

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user