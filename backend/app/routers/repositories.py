import logging
import os
import tempfile
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, Body
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_user
from app.database import get_db
from app.config import get_settings
from app.models.project import Project
from app.models.repository import Repository
from app.models.tag import Tag
from app.schemas.repository import RepositoryResponse, TagResponse, RetagRequest, UploadResponse
from app.schemas.common import PageResponse
from app.services.registry_client import get_registry_client
from app.services.sync_service import sync_project_repositories
from app.services.log_service import write_log
from app.services.image_service import delete_image_tag, retag_image

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["镜像管理"])


@router.get("/projects/{project_id}/repositories", response_model=PageResponse[RepositoryResponse])
async def list_project_repositories(
    project_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    # 按需同步 Registry 数据
    try:
        await sync_project_repositories(db, project)
        await db.flush()
    except Exception as e:
        logger.warning(f"同步 Registry 数据失败: {e}")

    # 查询
    repos_result = await db.execute(
        select(Repository)
        .where(Repository.project_id == project_id)
        .order_by(Repository.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    repos = repos_result.scalars().all()

    settings = get_settings()
    external = settings.external_url.rstrip("/")
    items = []
    for repo in repos:
        short_name = repo.name.split("/", 1)[-1] if "/" in repo.name else repo.name
        items.append(RepositoryResponse(
            id=repo.id,
            project_name=project.name,
            name=repo.name,
            short_name=short_name,
            description=repo.description,
            tag_count=repo.tag_count,
            total_size=repo.total_size,
            pull_count=repo.pull_count,
            created_at=repo.created_at,
            updated_at=repo.updated_at,
        ))

    total_result = await db.execute(
        select(Repository).where(Repository.project_id == project_id)
    )
    total = len(total_result.scalars().all())

    return PageResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/repositories/{repo_name:path}/tags", response_model=list[TagResponse])
async def list_repository_tags(
    repo_name: str,
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    settings = get_settings()
    registry = get_registry_client()
    external = settings.external_url.rstrip("/")

    # 直接从 Registry 获取最新 tags
    tag_names = await registry.list_tags(repo_name)
    tags = []
    for t_name in tag_names:
        manifest_info = await registry.get_manifest(repo_name, t_name)
        size = 0
        digest = ""
        arch = None
        os_name = None

        if manifest_info:
            digest = manifest_info.get("digest", "")
            manifest = manifest_info.get("manifest", {})
            config = manifest.get("config", {})
            layers = manifest.get("layers", [])
            size = config.get("size", 0) + sum(l.get("size", 0) for l in layers)

            config_digest = config.get("digest")
            if config_digest:
                try:
                    config_data = await registry.get_image_config(repo_name, config_digest)
                    if config_data:
                        arch = config_data.get("architecture")
                        os_name = config_data.get("os")
                except Exception:
                    pass

        # 构造 pull 命令
        host = external.replace("http://", "").replace("https://", "")
        pull_cmd = f"docker pull {host}/{repo_name}:{t_name}"

        tags.append(TagResponse(
            name=t_name,
            digest=digest,
            size_bytes=size,
            architecture=arch,
            os=os_name,
            pull_command=pull_cmd,
        ))

    return tags


@router.delete("/repositories/{repo_name:path}/tags/{tag_name}")
async def delete_tag(
    repo_name: str,
    tag_name: str,
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    success = await delete_image_tag(db, repo_name, tag_name)
    if not success:
        raise HTTPException(status_code=500, detail="删除镜像 Tag 失败")
    logger.info(f"镜像 {repo_name}:{tag_name} 删除成功，操作人: {username}")
    await write_log(action="delete", resource_type="tag", resource_name=f"{repo_name}:{tag_name}", username=username, db=db)
    return {"message": f"镜像 {repo_name}:{tag_name} 已删除"}


@router.post("/repositories/batch-delete-repos")
async def batch_delete_repos(
    repo_names: list[str] = Body(..., example=["proj/nginx", "proj/redis"]),
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    """批量删除多个仓库（含仓库下所有 Tag）"""
    from app.services import registry_storage as storage

    deleted = []
    failed = []
    for repo_name in repo_names:
        try:
            all_tags = storage.list_tags(repo_name)
            for t in all_tags:
                await delete_image_tag(db, repo_name, t)
            storage.delete_repository(repo_name)
            repo_result = await db.execute(
                select(Repository).where(Repository.name == repo_name)
            )
            repo = repo_result.scalar_one_or_none()
            if repo:
                tag_result = await db.execute(select(Tag).where(Tag.repository_id == repo.id))
                for tag in tag_result.scalars().all():
                    await db.delete(tag)
                await db.delete(repo)
            deleted.append(repo_name)
        except Exception as e:
            logger.warning(f"批量删除仓库失败 {repo_name}: {e}")
            failed.append(repo_name)

    if deleted:
        await write_log(action="batch_delete", resource_type="repository", resource_name=f"{len(deleted)} repos", username=username, detail=", ".join(deleted), db=db)
    logger.info(f"批量删除仓库完成: 成功 {len(deleted)}，失败 {len(failed)}，操作人: {username}")
    return {"deleted": len(deleted), "failed": len(failed), "message": f"删除完成：成功 {len(deleted)}，失败 {len(failed)}"}


@router.post("/repositories/batch-delete")
async def batch_delete_tags(
    items: list[dict] = Body(..., example=[{"repo_name": "proj/nginx", "tag": "latest"}]),
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    """批量删除多个镜像 Tag"""
    deleted = []
    failed = []
    for item in items:
        repo_name = item.get("repo_name", "")
        tag_name = item.get("tag", "")
        if not repo_name or not tag_name:
            continue
        try:
            success = await delete_image_tag(db, repo_name, tag_name)
            if success:
                deleted.append(f"{repo_name}:{tag_name}")
            else:
                failed.append(f"{repo_name}:{tag_name}")
        except Exception as e:
            logger.warning(f"批量删除失败 {repo_name}:{tag_name}: {e}")
            failed.append(f"{repo_name}:{tag_name}")

    if deleted:
        await write_log(action="batch_delete", resource_type="tag", resource_name=f"{len(deleted)} tags", username=username, detail=", ".join(deleted), db=db)
    logger.info(f"批量删除完成: 成功 {len(deleted)}，失败 {len(failed)}，操作人: {username}")
    return {"deleted": len(deleted), "failed": len(failed), "message": f"删除完成：成功 {len(deleted)}，失败 {len(failed)}"}


@router.post("/repositories/{repo_name:path}/retag")
async def retag(
    repo_name: str,
    req: RetagRequest,
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    success = await retag_image(db, repo_name, req.source_tag, req.new_name, req.new_tag)
    if not success:
        raise HTTPException(status_code=500, detail="镜像 Retag 失败")
    detail = f"{repo_name}:{req.source_tag} → {req.new_name}:{req.new_tag}"
    logger.info(f"Retag: {detail}，操作人: {username}")
    await write_log(action="retag", resource_type="tag", resource_name=detail, username=username, db=db)
    return {"message": f"Retag 成功: {req.new_name}:{req.new_tag}"}


@router.post("/repositories/upload", response_model=UploadResponse)
async def upload_image(
    file: UploadFile = File(...),
    project_name: str = Form(...),
    image_name: str = Form(None),
    tag: str = Form("latest"),
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    """Web 上传 tar 包方式导入镜像（直接解析写入存储，无需 Docker CLI）"""
    from app.services.image_service import parse_tar_image_info, import_tar_to_registry
    from app.services.sync_service import sync_on_push

    if not file.filename or not (file.filename.endswith(".tar") or file.filename.endswith(".tar.gz")):
        raise HTTPException(status_code=400, detail="仅支持 .tar 或 .tar.gz 文件")

    result = await db.execute(select(Project).where(Project.name == project_name))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail=f"项目 '{project_name}' 不存在")

    upload_path = "/data/uploads"
    os.makedirs(upload_path, exist_ok=True)

    with tempfile.NamedTemporaryFile(dir=upload_path, suffix=".tar", delete=False) as tmp:
        tmp_path = tmp.name
        while chunk := await file.read(1024 * 1024):
            tmp.write(chunk)

    try:
        info = await parse_tar_image_info(tmp_path)
        if not info:
            raise HTTPException(status_code=400, detail="无法解析 tar 包中的镜像信息")

        if not image_name and info["repo_tags"]:
            original = info["repo_tags"][0]
            parts = original.rsplit(":", 1)
            image_name = parts[0].split("/")[-1]
            if tag == "latest" and len(parts) > 1:
                tag = parts[1]

        if not image_name:
            image_name = file.filename.replace(".tar.gz", "").replace(".tar", "")

        target_repo = f"{project_name}/{image_name}"

        result = import_tar_to_registry(tmp_path, target_repo, tag)

        # 同步元数据到 SQLite
        await sync_on_push(db, target_repo, tag)
        await db.flush()

        await write_log(action="upload", resource_type="tag", resource_name=f"{target_repo}:{tag}", username=username, db=db)
        logger.info(f"镜像上传成功: {target_repo}:{tag}，{result['layers']} 层，操作人: {username}")
        return UploadResponse(message="上传成功", repository=target_repo, tag=tag)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"镜像上传失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"镜像导入失败: {str(e)}")
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


@router.get("/repositories/{repo_name:path}/pull-command")
async def get_pull_command(
    repo_name: str,
    tag_name: str = Query("latest"),
    username: str = Depends(get_current_user),
):
    settings = get_settings()
    host = settings.external_url.replace("http://", "").replace("https://", "")
    return {"command": f"docker pull {host}/{repo_name}:{tag_name}"}


@router.get("/repositories/{repo_name:path}/tags/{tag_name}/export")
async def export_single_image(
    repo_name: str,
    tag_name: str,
    username: str = Depends(get_current_user),
):
    """导出单个镜像为 tar.gz"""
    from app.services.image_service import export_images_to_tar

    try:
        tmp_path = export_images_to_tar([{"repo_name": repo_name, "tag": tag_name}])
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"镜像导出失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")

    safe_name = repo_name.replace("/", "_")
    filename = f"{safe_name}_{tag_name}.tar.gz"

    await write_log(action="export", resource_type="tag", resource_name=f"{repo_name}:{tag_name}", username=username)

    return FileResponse(
        tmp_path,
        media_type="application/gzip",
        filename=filename,
        background=BackgroundTask(os.unlink, tmp_path),
    )


@router.post("/repositories/export-batch")
async def export_batch_images(
    images: list[dict] = Body(..., example=[{"repo_name": "proj/nginx", "tag": "latest"}]),
    username: str = Depends(get_current_user),
):
    """批量导出多个镜像为单个 tar.gz"""
    from app.services.image_service import export_images_to_tar

    if not images:
        raise HTTPException(status_code=400, detail="请选择要导出的镜像")

    try:
        tmp_path = export_images_to_tar(images)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"批量导出失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")

    names = [f"{i['repo_name']}:{i['tag']}" for i in images]
    await write_log(action="export_batch", resource_type="tag", resource_name=f"{len(images)} images", username=username, detail=", ".join(names))

    filename = f"images-batch-{len(images)}.tar.gz" if len(images) > 1 else f"{images[0]['repo_name'].replace('/', '_')}_{images[0]['tag']}.tar.gz"

    return FileResponse(
        tmp_path,
        media_type="application/gzip",
        filename=filename,
        background=BackgroundTask(os.unlink, tmp_path),
    )
