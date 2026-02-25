"""Registry ↔ SQLite 元数据同步服务"""
import logging
from datetime import datetime

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.models.repository import Repository
from app.models.tag import Tag
from app.services.registry_client import RegistryClient, get_registry_client

logger = logging.getLogger(__name__)


async def sync_all(db: AsyncSession):
    """全量同步：扫描 Registry 存储，自动创建缺失的项目和仓库记录"""
    from app.services import registry_storage as storage

    registry = get_registry_client()
    all_repos = await registry.list_repositories()

    # 过滤掉无 tag 的空仓库（并清理磁盘残留）
    valid_repos = []
    for repo_name in all_repos:
        tags = storage.list_tags(repo_name)
        if tags:
            valid_repos.append(repo_name)
        else:
            storage._cleanup_empty_repo(repo_name)

    # 按项目名分组
    project_repos: dict[str, list[str]] = {}
    for repo_name in valid_repos:
        parts = repo_name.split("/", 1)
        if len(parts) < 2:
            continue
        project_name = parts[0]
        project_repos.setdefault(project_name, []).append(repo_name)

    # 同步每个项目
    for project_name, repos in project_repos.items():
        result = await db.execute(select(Project).where(Project.name == project_name))
        project = result.scalar_one_or_none()
        if not project:
            project = Project(
                name=project_name,
                display_name=project_name,
            )
            db.add(project)
            await db.flush()
            logger.info(f"自动创建项目: {project_name}")

        await sync_project_repositories(db, project, registry)

    await db.flush()


async def sync_on_push(db: AsyncSession, repo_name: str, tag_name: str):
    """push 完成后的即时同步：确保项目和仓库记录存在"""
    parts = repo_name.split("/", 1)
    if len(parts) < 2:
        return
    project_name = parts[0]

    # 确保项目存在
    result = await db.execute(select(Project).where(Project.name == project_name))
    project = result.scalar_one_or_none()
    if not project:
        project = Project(name=project_name, display_name=project_name)
        db.add(project)
        await db.flush()
        logger.info(f"Push 触发自动创建项目: {project_name}")

    # 同步该项目下的仓库
    registry = get_registry_client()
    await sync_project_repositories(db, project, registry)
    await db.flush()


async def sync_project_repositories(db: AsyncSession, project: Project, registry: RegistryClient = None):
    """同步单个项目下的镜像仓库数据"""
    if registry is None:
        registry = get_registry_client()

    all_repos = await registry.list_repositories()
    project_repos = [r for r in all_repos if r.startswith(f"{project.name}/")]

    existing = await db.execute(
        select(Repository).where(Repository.project_id == project.id)
    )
    existing_map = {r.name: r for r in existing.scalars().all()}

    synced_names = set()
    for repo_name in project_repos:
        synced_names.add(repo_name)
        tags = await registry.list_tags(repo_name)

        repo = existing_map.get(repo_name)
        if not repo:
            repo = Repository(
                project_id=project.id,
                name=repo_name,
                tag_count=len(tags),
            )
            db.add(repo)
            await db.flush()

        await _sync_repository_tags(db, repo, tags, registry)

        repo.tag_count = len(tags)
        total_size = await db.execute(
            select(func.sum(Tag.size_bytes)).where(Tag.repository_id == repo.id)
        )
        repo.total_size = total_size.scalar() or 0
        repo.updated_at = datetime.utcnow()

    for name, repo in existing_map.items():
        if name not in synced_names:
            await db.delete(repo)

    project.image_count = len(project_repos)


async def _sync_repository_tags(db: AsyncSession, repo: Repository, tag_names: list[str], registry: RegistryClient):
    """同步仓库的 tag 列表"""
    existing = await db.execute(
        select(Tag).where(Tag.repository_id == repo.id)
    )
    existing_map = {t.name: t for t in existing.scalars().all()}

    synced = set()
    for tag_name in tag_names:
        synced.add(tag_name)
        tag = existing_map.get(tag_name)

        manifest_info = await registry.get_manifest(repo.name, tag_name)
        digest = ""
        size_bytes = 0
        arch = None
        os_name = None

        if manifest_info:
            digest = manifest_info.get("digest", "")
            manifest = manifest_info.get("manifest", {})

            config = manifest.get("config", {})
            layers = manifest.get("layers", [])
            size_bytes = config.get("size", 0) + sum(l.get("size", 0) for l in layers)

            config_digest = config.get("digest")
            if config_digest:
                try:
                    config_data = await registry.get_image_config(repo.name, config_digest)
                    if config_data:
                        arch = config_data.get("architecture")
                        os_name = config_data.get("os")
                except Exception:
                    pass

        if tag:
            tag.digest = digest
            tag.size_bytes = size_bytes
            tag.architecture = arch
            tag.os = os_name
        else:
            tag = Tag(
                repository_id=repo.id,
                name=tag_name,
                digest=digest,
                size_bytes=size_bytes,
                architecture=arch,
                os=os_name,
            )
            db.add(tag)

    for name, tag in existing_map.items():
        if name not in synced:
            await db.delete(tag)
