import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.database import get_db
from app.models.project import Project
from app.models.repository import Repository
from app.models.tag import Tag
from app.models.log import OperationLog
from app.services import registry_storage as storage

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/system", tags=["系统管理"])


@router.get("/stats")
async def get_stats(
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    # 先全量同步 Registry → SQLite，确保统计数据准确
    from app.services.sync_service import sync_all
    try:
        await sync_all(db)
        await db.flush()
    except Exception as e:
        logger.warning(f"仪表盘同步失败: {e}")

    project_count = (await db.execute(select(func.count()).select_from(Project))).scalar() or 0
    repo_count = (await db.execute(select(func.count()).select_from(Repository))).scalar() or 0
    tag_count = (await db.execute(select(func.count()).select_from(Tag))).scalar() or 0
    total_size = (await db.execute(select(func.sum(Tag.size_bytes)))).scalar() or 0
    disk_usage = storage.get_disk_usage()

    return {
        "project_count": project_count,
        "repository_count": repo_count,
        "tag_count": tag_count,
        "total_size": total_size,
        "disk_usage": disk_usage,
    }


@router.post("/gc")
async def trigger_gc(
    username: str = Depends(get_current_user),
):
    """手动触发垃圾回收"""
    logger.info(f"触发 GC，操作人: {username}")
    try:
        result = storage.garbage_collect()
        msg = f"GC 完成：删除 {result['deleted_blobs']} 个 blob，释放 {result['freed_bytes']} 字节"
        logger.info(msg)
        return {"message": msg, "output": msg, **result}
    except Exception as e:
        logger.error(f"GC 执行失败: {e}")
        return {"message": f"GC 执行失败: {str(e)}"}


@router.get("/logs")
async def get_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    action: str = Query(None),
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    query = select(OperationLog)
    if action:
        query = query.where(OperationLog.action == action)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    query = query.order_by(OperationLog.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    logs = result.scalars().all()

    return {
        "items": [
            {
                "id": log.id,
                "username": log.username,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_name": log.resource_name,
                "detail": log.detail,
                "ip_address": log.ip_address,
                "created_at": str(log.created_at) if log.created_at else None,
            }
            for log in logs
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
