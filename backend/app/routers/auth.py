import logging
import base64
from fastapi import APIRouter, HTTPException, Depends, Request, Query
from typing import Optional

from app.schemas.auth import LoginRequest, LoginResponse, UserInfo, PasswordChangeRequest
from app.services.auth_service import authenticate_user, change_password
from app.auth import create_access_token, create_registry_token, get_current_user, verify_password
from app.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/auth", tags=["认证"])


@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest, request: Request):
    success = await authenticate_user(req.username, req.password)
    if not success:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    token = create_access_token({"sub": req.username})
    ip = request.headers.get("X-Real-IP", request.client.host if request.client else "")
    logger.info(f"用户 '{req.username}' 登录成功，IP: {ip}")

    from app.services.log_service import write_log
    await write_log(action="login", resource_type="user", resource_name=req.username, username=req.username, ip_address=ip)

    return LoginResponse(access_token=token, username=req.username)


@router.post("/logout")
async def logout(username: str = Depends(get_current_user)):
    logger.info(f"用户 '{username}' 注销")
    return {"message": "注销成功"}


@router.get("/me", response_model=UserInfo)
async def get_me(username: str = Depends(get_current_user)):
    return UserInfo(username=username)


@router.put("/password")
async def update_password(
    req: PasswordChangeRequest,
    username: str = Depends(get_current_user),
):
    success = await change_password(username, req.old_password, req.new_password)
    if not success:
        raise HTTPException(status_code=400, detail="旧密码不正确")
    return {"message": "密码修改成功"}


@router.get("/token")
async def get_registry_token(
    request: Request,
    service: Optional[str] = Query(None),
    scope: Optional[str] = Query(None),
    account: Optional[str] = Query(None),
):
    """Docker Registry Token 认证端点

    Docker 客户端在 push/pull 时通过此端点获取 Bearer Token。
    支持 Basic Auth 头传递用户名密码。
    """
    settings = get_settings()

    # 从 Authorization 头解析 Basic Auth
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Basic "):
        try:
            decoded = base64.b64decode(auth_header[6:]).decode("utf-8")
            username, password = decoded.split(":", 1)
        except Exception:
            raise HTTPException(status_code=401, detail="认证信息格式错误")

        success = await authenticate_user(username, password)
        if not success:
            raise HTTPException(status_code=401, detail="用户名或密码错误")
    else:
        raise HTTPException(
            status_code=401,
            detail="需要认证",
            headers={"WWW-Authenticate": f'Basic realm="{settings.token_service}"'},
        )

    # 解析 scope（例如 "repository:myproject/myimage:push,pull"）
    access = []
    if scope:
        parts = scope.split(":")
        if len(parts) >= 3:
            access.append({
                "type": parts[0],
                "name": parts[1],
                "actions": parts[2].split(","),
            })

    from datetime import datetime, timezone
    token = create_registry_token(access)
    return {
        "token": token,
        "access_token": token,
        "expires_in": 3600,
        "issued_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
    }
