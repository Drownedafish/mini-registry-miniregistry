import logging
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models.project import Project
from app.models.repository import Repository
from app.models.tag import Tag
from app.models.label import Label

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/search", tags=["搜索"])


@router.get("")
async def global_search(
    q: str = Query(..., min_length=1),
    label: Optional[str] = None,
    project: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    keyword = f"%{q}%"

    # 搜索项目
    project_query = select(Project).options(selectinload(Project.labels)).where(
        or_(
            Project.name.ilike(keyword),
            Project.display_name.ilike(keyword),
            Project.description.ilike(keyword),
        )
    )
    project_result = await db.execute(project_query)
    projects = project_result.scalars().unique().all()

    # 搜索仓库
    repo_query = select(Repository).where(Repository.name.ilike(keyword))
    repo_result = await db.execute(repo_query)
    repos = repo_result.scalars().all()

    # 搜索 Tag（关联仓库名以便跳转）
    tag_query = select(Tag, Repository.name.label("repo_name")).join(
        Repository, Tag.repository_id == Repository.id
    ).where(Tag.name.ilike(keyword))
    tag_result = await db.execute(tag_query)
    tag_rows = tag_result.all()

    return {
        "projects": [
            {
                "id": p.id,
                "name": p.name,
                "display_name": p.display_name,
                "description": p.description,
                "labels": [{"id": l.id, "name": l.name, "color": l.color} for l in p.labels],
            }
            for p in projects
        ],
        "repositories": [
            {"id": r.id, "name": r.name, "tag_count": r.tag_count, "project_id": r.project_id}
            for r in repos
        ],
        "tags": [
            {
                "id": row.Tag.id, "name": row.Tag.name,
                "repository_id": row.Tag.repository_id,
                "digest": row.Tag.digest, "repo_name": row.repo_name,
            }
            for row in tag_rows
        ],
    }
