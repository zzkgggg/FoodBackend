from pydantic import BaseModel, EmailStr


class GetCodeRequest(BaseModel):
    phone: str | None = None
    email: EmailStr | None = None


class RegisterRequest(BaseModel):
    phone: str | None = None
    email: EmailStr | None = None
    code: str
    password: str | None = None
    nickname: str | None = None


class LoginRequest(BaseModel):
    phone: str | None = None
    email: EmailStr | None = None
    code: str | None = None
    password: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

