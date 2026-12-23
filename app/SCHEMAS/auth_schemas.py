from typing import Annotated

from pydantic import BaseModel,EmailStr,Field,field_validator,AfterValidator


def check_new_password(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password cannot exceed 72 bytes")
    if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
        raise ValueError("Password must contain a letter and a number")
    return value


NewPassword = Annotated[str, Field(min_length=8, max_length=48), AfterValidator(check_new_password)]
Otp = Annotated[str, Field(pattern=r"^[0-9]{6}$")]


class RegisterSchema(BaseModel):
    full_name : str = Field(min_length=2 , max_length= 50)
    email : EmailStr
    password : NewPassword

class UserResponse(BaseModel):

    user_id: str
    full_name: str
    email: EmailStr
    is_verified: bool




class LoginSchema(BaseModel):
    email:EmailStr
    password: str
    @field_validator("password")
    @classmethod
    def validate_password_length(cls, value):
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password cannot exceed 72 bytes")
        return value 


class ForgotPassswordSchema(BaseModel):
    email: EmailStr


class ResetPasswordSchema(BaseModel):
    email: EmailStr
    otp: Otp
    new_password: NewPassword


class EmailSchema(BaseModel):
    email: EmailStr


class VerifyEmailSchema(BaseModel):
    email: EmailStr
    otp: Otp


class RefreshSchema(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=200)


class ChangePasswordSchema(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: NewPassword


from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    MONGO_URI: str

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

settings = Settings()