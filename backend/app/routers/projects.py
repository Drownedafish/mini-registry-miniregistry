import logging
from typing import Optional, List

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models.project import Project
from app.models.label import Label
from app.models.repository import Repository
from app.models.tag import Tag
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse
from app.schemas.common import PageResponse
from app.services.sync_service import sync_project_repositories
from app.services.log_service import write_log

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/projects", tags=["项目管理"])


@router.get("", response_model=PageResponse[ProjectResponse])
async def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    label_id: Optional[int] = None,
    q: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    query = select(Project).options(selectinload(Project.labels))

    if label_id:
        query = query.join(Project.labels).where(Label.id == label_id)
    if q:
        query = query.where(
            Project.name.ilike(f"%{q}%") | Project.display_name.ilike(f"%{q}%")
        )

    # 总数
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # 分页
    query = query.order_by(Project.updated_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    projects = result.scalars().unique().all()

    return PageResponse(
        items=[ProjectResponse.model_validate(p) for p in projects],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ProjectResponse, status_code=201)
async def create_project(
    req: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    existing = await db.execute(select(Project).where(Project.name == req.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"项目名 '{req.name}' 已存在")

    project = Project(
        name=req.name,
        display_name=req.display_name or req.name,
        description=req.description,
    )

    if req.label_ids:
        labels_result = await db.execute(select(Label).where(Label.id.in_(req.label_ids)))
        project.labels = list(labels_result.scalars().all())

    db.add(project)
    await db.flush()

    # 重新查询确保 labels 关系正确加载
    fresh = await db.execute(
        select(Project).options(selectinload(Project.labels)).where(Project.id == project.id)
    )
    project = fresh.scalar_one()
    logger.info(f"项目 '{req.name}' 创建成功，操作人: {username}")
    await write_log(action="create", resource_type="project", resource_name=req.name, username=username, db=db)
    return ProjectResponse.model_validate(project)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    result = await db.execute(
        select(Project).options(selectinload(Project.labels)).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    return ProjectResponse.model_validate(project)


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    req: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    result = await db.execute(
        select(Project).options(selectinload(Project.labels)).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    if req.display_name is not None:
        project.display_name = req.display_name
    if req.description is not None:
        project.description = req.description
    if req.label_ids is not None:
        labels_result = await db.execute(select(Label).where(Label.id.in_(req.label_ids)))
        project.labels = list(labels_result.scalars().all())

    await db.flush()

    # 重新查询确保 labels 关系正确加载
    fresh = await db.execute(
        select(Project).options(selectinload(Project.labels)).where(Project.id == project_id)
    )
    project = fresh.scalar_one()
    logger.info(f"项目 '{project.name}' 更新成功，操作人: {username}")
    await write_log(action="update", resource_type="project", resource_name=project.name, username=username, db=db)
    return ProjectResponse.model_validate(project)


@router.delete("/{project_id}")
async def delete_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    result = await db.execute(
        select(Project).options(selectinload(Project.labels)).where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    await _delete_project_internal(db, project, username)
    return {"message": f"项目 '{project.name}' 已删除"}


@router.post("/batch-delete")
async def batch_delete_projects(
    project_ids: List[int] = Body(..., example=[1, 2, 3]),
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    """批量删除多个项目"""
    deleted = []
    failed = []
    for pid in project_ids:
        result = await db.execute(
            select(Project).options(selectinload(Project.labels)).where(Project.id == pid)
        )
        project = result.scalar_one_or_none()
        if not project:
            continue
        try:
            await _delete_project_internal(db, project, username)
            deleted.append(project.name)
        except Exception as e:
            logger.warning(f"批量删除项目失败 {pid}: {e}")
            failed.append(str(pid))

    if deleted:
        await write_log(action="batch_delete", resource_type="project", resource_name=f"{len(deleted)} projects", username=username, detail=", ".join(deleted), db=db)
    logger.info(f"批量删除项目完成: 成功 {len(deleted)}，失败 {len(failed)}，操作人: {username}")
    return {"deleted": len(deleted), "failed": len(failed), "message": f"删除完成：成功 {len(deleted)}，失败 {len(failed)}"}


async def _delete_project_internal(db: AsyncSession, project: Project, username: str):
    """内部方法：删除单个项目及其所有关联数据"""
    import shutil, os
    from app.services import registry_storage as storage

    project_name = project.name

    repos_on_disk = storage.list_repositories()
    for repo_name in repos_on_disk:
        if repo_name.startswith(f"{project_name}/"):
            storage.delete_repository(repo_name)
    project_dir = os.path.join(storage.REGISTRY_DATA_DIR, "repositories", project_name)
    if os.path.isdir(project_dir):
        shutil.rmtree(project_dir, ignore_errors=True)

    repo_result = await db.execute(
        select(Repository).where(Repository.project_id == project.id)
    )
    for repo in repo_result.scalars().all():
        tag_result = await db.execute(select(Tag).where(Tag.repository_id == repo.id))
        for tag in tag_result.scalars().all():
            await db.delete(tag)
        await db.delete(repo)

    await db.delete(project)
    logger.info(f"项目 '{project_name}' 及其所有镜像删除成功，操作人: {username}")
    await write_log(action="delete", resource_type="project", resource_name=project_name, username=username, db=db)
