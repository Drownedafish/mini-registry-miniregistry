"""内嵌 Docker Registry V2 API 实现

完整兼容 docker push/pull 协议，无需外部 registry:2 容器。
"""
import logging
import hashlib
import json
import os
from typing import Optional

from fastapi import APIRouter, Request, Response, Header
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.services import registry_storage as storage
from app.auth import create_registry_token

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Registry V2"])


def _check_auth(request: Request) -> Optional[Response]:
    """检查认证，未认证时返回 401 响应"""
    settings = get_settings()
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        from app.auth import decode_token
        token = auth_header[7:]
        payload = decode_token(token)
        if payload is not None:
            return None

    # 返回 401 要求认证
    return Response(
        status_code=401,
        headers={
            "WWW-Authenticate": (
                f'Bearer realm="{settings.external_url}/api/v1/auth/token",'
                f'service="{settings.token_service}"'
            ),
            "Docker-Distribution-Api-Version": "registry/2.0",
        },
    )


@router.get("/v2/")
async def v2_check(request: Request):
    """API 版本检查"""
    auth_resp = _check_auth(request)
    if auth_resp:
        return auth_resp
    return Response(
        status_code=200,
        headers={"Docker-Distribution-Api-Version": "registry/2.0"},
    )


@router.get("/v2/_catalog")
async def v2_catalog(request: Request):
    auth_resp = _check_auth(request)
    if auth_resp:
        return auth_resp
    repos = storage.list_repositories()
    return {"repositories": repos}


@router.get("/v2/{name:path}/tags/list")
async def v2_tags_list(name: str, request: Request):
    auth_resp = _check_auth(request)
    if auth_resp:
        return auth_resp

    # 排除非仓库路径
    if name.startswith("_") or "/blobs/" in name or "/manifests/" in name:
        return Response(status_code=404)

    tags = storage.list_tags(name)
    return {"name": name, "tags": tags if tags else None}


@router.head("/v2/{name:path}/manifests/{reference}")
@router.get("/v2/{name:path}/manifests/{reference}")
async def v2_get_manifest(name: str, reference: str, request: Request):
    auth_resp = _check_auth(request)
    if auth_resp:
        return auth_resp

    result = storage.get_manifest(name, reference)
    if result is None:
        return Response(status_code=404, content=json.dumps({"errors": [{"code": "MANIFEST_UNKNOWN"}]}))

    content, digest, content_type = result

    if request.method == "HEAD":
        return Response(
            status_code=200,
            headers={
                "Content-Type": content_type,
                "Docker-Content-Digest": digest,
                "Content-Length": str(len(content)),
                "Docker-Distribution-Api-Version": "registry/2.0",
            },
        )

    return Response(
        content=content,
        status_code=200,
        headers={
            "Content-Type": content_type,
            "Docker-Content-Digest": digest,
            "Docker-Distribution-Api-Version": "registry/2.0",
        },
    )


@router.put("/v2/{name:path}/manifests/{reference}")
async def v2_put_manifest(name: str, reference: str, request: Request):
    auth_resp = _check_auth(request)
    if auth_resp:
        return auth_resp

    content = await request.body()
    content_type = request.headers.get("Content-Type", "application/vnd.docker.distribution.manifest.v2+json")

    digest = storage.put_manifest(name, reference, content, content_type)
    logger.info(f"Manifest 推送成功: {name}:{reference} ({digest})")

    # Push 成功后自动同步元数据并记录日志
    try:
        from app.database import async_session
        from app.services.sync_service import sync_on_push
        from app.services.log_service import write_log
        async with async_session() as db:
            await sync_on_push(db, name, reference)
            await write_log(action="push", resource_type="tag", resource_name=f"{name}:{reference}", db=db)
            await db.commit()
    except Exception as e:
        logger.warning(f"Push 后同步元数据失败（不影响推送）: {e}")

    return Response(
        status_code=201,
        headers={
            "Docker-Content-Digest": digest,
            "Location": f"/v2/{name}/manifests/{digest}",
            "Docker-Distribution-Api-Version": "registry/2.0",
        },
    )


@router.delete("/v2/{name:path}/manifests/{reference}")
async def v2_delete_manifest(name: str, reference: str, request: Request):
    auth_resp = _check_auth(request)
    if auth_resp:
        return auth_resp

    success = storage.delete_manifest(name, reference)
    if not success:
        return Response(status_code=404)

    logger.info(f"Manifest 删除成功: {name} ({reference})")
    return Response(status_code=202)


@router.head("/v2/{name:path}/blobs/{digest}")
async def v2_head_blob(name: str, digest: str, request: Request):
    auth_resp = _check_auth(request)
    if auth_resp:
        return auth_resp

    if not storage.blob_exists(digest):
        return Response(status_code=404)

    size = storage.get_blob_size(digest)
    return Response(
        status_code=200,
        headers={
            "Content-Length": str(size),
            "Docker-Content-Digest": digest,
            "Content-Type": "application/octet-stream",
        },
    )


@router.get("/v2/{name:path}/blobs/{digest}")
async def v2_get_blob(name: str, digest: str, request: Request):
    auth_resp = _check_auth(request)
    if auth_resp:
        return auth_resp

    if not storage.blob_exists(digest):
        return Response(status_code=404)

    bp = storage.blob_path(digest)
    size = os.path.getsize(bp)

    def iter_file():
        with open(bp, "rb") as f:
            while chunk := f.read(8192 * 16):
                yield chunk

    return StreamingResponse(
        iter_file(),
        status_code=200,
        headers={
            "Content-Length": str(size),
            "Docker-Content-Digest": digest,
            "Content-Type": "application/octet-stream",
        },
    )


@router.post("/v2/{name:path}/blobs/uploads/")
async def v2_start_upload(name: str, request: Request):
    auth_resp = _check_auth(request)
    if auth_resp:
        return auth_resp

    # 检查是否是 mount 请求（跨仓库 blob 共享）
    mount_digest = request.query_params.get("mount")
    from_repo = request.query_params.get("from")
    if mount_digest and storage.blob_exists(mount_digest):
        return Response(
            status_code=201,
            headers={
                "Docker-Content-Digest": mount_digest,
                "Location": f"/v2/{name}/blobs/{mount_digest}",
            },
        )

    upload_uuid = storage.start_upload()

    # 检查是否有 digest 参数（单次完整上传）
    digest = request.query_params.get("digest")
    if digest:
        body = await request.body()
        if body:
            storage.append_upload(upload_uuid, body)
        storage.complete_upload(upload_uuid, digest)
        return Response(
            status_code=201,
            headers={
                "Docker-Content-Digest": digest,
                "Location": f"/v2/{name}/blobs/{digest}",
            },
        )

    return Response(
        status_code=202,
        headers={
            "Location": f"/v2/{name}/blobs/uploads/{upload_uuid}",
            "Docker-Upload-UUID": upload_uuid,
            "Range": "0-0",
        },
    )


@router.patch("/v2/{name:path}/blobs/uploads/{upload_uuid}")
async def v2_patch_upload(name: str, upload_uuid: str, request: Request):
    auth_resp = _check_auth(request)
    if auth_resp:
        return auth_resp

    body = await request.body()
    try:
        current_size = storage.append_upload(upload_uuid, body)
    except FileNotFoundError:
        return Response(status_code=404)

    return Response(
        status_code=202,
        headers={
            "Location": f"/v2/{name}/blobs/uploads/{upload_uuid}",
            "Docker-Upload-UUID": upload_uuid,
            "Range": f"0-{current_size - 1}",
        },
    )


@router.put("/v2/{name:path}/blobs/uploads/{upload_uuid}")
async def v2_complete_upload(name: str, upload_uuid: str, request: Request):
    auth_resp = _check_auth(request)
    if auth_resp:
        return auth_resp

    digest = request.query_params.get("digest", "")
    if not digest:
        return Response(status_code=400, content='{"errors":[{"code":"DIGEST_INVALID"}]}')

    # 追加最后一块数据（如果有）
    body = await request.body()
    if body:
        try:
            storage.append_upload(upload_uuid, body)
        except FileNotFoundError:
            return Response(status_code=404)

    success = storage.complete_upload(upload_uuid, digest)
    if not success:
        return Response(status_code=404)

    return Response(
        status_code=201,
        headers={
            "Docker-Content-Digest": digest,
            "Location": f"/v2/{name}/blobs/{digest}",
        },
    )


@router.delete("/v2/{name:path}/blobs/uploads/{upload_uuid}")
async def v2_cancel_upload(name: str, upload_uuid: str, request: Request):
    storage.cancel_upload(upload_uuid)
    return Response(status_code=204)
