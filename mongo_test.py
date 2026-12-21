from fastapi import APIRouter, Depends

from app.SERVICES.auth_service import get_current_user

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me")
async def get_my_profile(
    current_user: dict = Depends(get_current_user)
):
    return {
        "user_id": current_user["_id"],
        "email": current_user["email"],
        "full_name": current_user["full_name"]
    }