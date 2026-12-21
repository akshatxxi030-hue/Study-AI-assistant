from pydantic import BaseModel,EmailStr,Field,field_validator


class RegisterSchema(BaseModel):
    full_name : str = Field(min_length=2 , max_length= 50)
    email : EmailStr
    password : str = Field(min_length=8, max_length=48)
    @field_validator("password")
    @classmethod
    def validate_password_length(cls, value):
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password cannot exceed 72 bytes")

        return value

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
    otp:str=Field(min_length=6, max_length=6)
    new_password: str = Field(min_length=8, max_length=128)
    

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    MONGO_URI: str

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

settings = Settings()