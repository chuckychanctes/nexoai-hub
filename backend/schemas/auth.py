from typing import Literal

from pydantic import BaseModel

from backend.schemas.user import UserSchema


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class AuthUserResponse(BaseModel):
    user: UserSchema
