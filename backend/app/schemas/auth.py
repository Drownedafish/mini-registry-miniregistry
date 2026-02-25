from pydantic import BaseModel
from typing import Optional


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


class UserInfo(BaseModel):
    username: str


class PasswordChangeRequest(BaseModel):
    old_password: str
    new_password: str


class TokenRequest(BaseModel):
    """Docker Registry Token 认证请求"""
    service: Optional[str] = None
    scope: Optional[str] = None
    account: Optional[str] = None
