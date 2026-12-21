from fastapi import APIRouter, Request, HTTPException
from fastapi import Depends
from app.SCHEMAS.auth_schemas import RegisterSchema,LoginSchema
from app.SERVICES.auth_service import register_user,login_user,get_current_user


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register")
async def register(data: RegisterSchema, request: Request):

    db = request.app.state.db

    try:
        result = await register_user(data, db)
        return result

    except ValueError as e:
        raise HTTPException(
            status_code=409,
            detail=str(e)
        )




@router.post("/login")
async def login(data:LoginSchema,request:Request):
    db= request.app.state.db

    try:
        result= await login_user(data, db)
        return result

    except ValueError as e:
        raise HTTPException(
            status_code=401,
            detail=str(e)
        )




@router.get("/profile")
async def profile(current_user: dict = Depends(get_current_user)):

    return {
        "email": current_user["email"],
        "full_name": current_user["full_name"]
    }