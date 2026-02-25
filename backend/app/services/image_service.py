"""镜像上传/删除/更名业务逻辑"""
import gzip
import hashlib
import logging
import os
import tarfile
import json
import tempfile
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.repository import Repository
from app.models.tag import Tag
from app.services.registry_client import get_registry_client
from app.services import registry_storage as storage

logger = logging.getLogger(__name__)


async def delete_image_tag(db: AsyncSession, repo_name: str, tag_name: str) -> bool:
    """删除指定镜像 Tag（数据库 + 磁盘）"""
    from app.services import registry_storage as storage

    # 删除磁盘上的 tag 目录（自动清理空仓库）
    storage.delete_tag(repo_name, tag_name)

    # 删除数据库中的 Tag 记录
    result = await db.execute(
        select(Tag).join(Repository).where(
            Repository.name == repo_name,
            Tag.name == tag_name,
        )
    )
    tag = result.scalar_one_or_none()
    if tag:
        await db.delete(tag)

    # 如果该仓库已无 tag，删除仓库数据库记录
    remaining_tags = storage.list_tags(repo_name)
    if not remaining_tags:
        repo_result = await db.execute(
            select(Repository).where(Repository.name == repo_name)
        )
        repo = repo_result.scalar_one_or_none()
        if repo:
            await db.delete(repo)
            logger.info(f"仓库 {repo_name} 已无 tag，同步删除仓库记录")

    logger.info(f"镜像 Tag 删除成功: {repo_name}:{tag_name}")
    return True


async def retag_image(db: AsyncSession, repo_name: str, source_tag: str, new_repo_name: str, new_tag: str) -> bool:
    """镜像更名/重新打 Tag：复制 manifest 到新位置"""
    registry = get_registry_client()

    manifest_info = await registry.get_manifest(repo_name, source_tag)
    if not manifest_info:
        logger.error(f"未找到源镜像: {repo_name}:{source_tag}")
        return False

    manifest = manifest_info["manifest"]
    content_type = manifest_info["content_type"]

    success = await registry.put_manifest(new_repo_name, new_tag, manifest, content_type)
    if not success:
        logger.error(f"写入新 manifest 失败: {new_repo_name}:{new_tag}")
        return False

    logger.info(f"Retag 成功: {repo_name}:{source_tag} → {new_repo_name}:{new_tag}")
    return True


async def parse_tar_image_info(file_path: str) -> Optional[dict]:
    """解析 tar 包中的镜像信息"""
    try:
        with tarfile.open(file_path, "r:*") as tar:
            manifest_member = None
            for member in tar.getmembers():
                if member.name == "manifest.json":
                    manifest_member = member
                    break

            if not manifest_member:
                return None

            f = tar.extractfile(manifest_member)
            if not f:
                return None

            manifest = json.loads(f.read())
            if not manifest:
                return None

            # manifest.json 是一个数组
            entry = manifest[0]
            repo_tags = entry.get("RepoTags", [])

            return {
                "repo_tags": repo_tags,
                "layers": entry.get("Layers", []),
                "config": entry.get("Config", ""),
            }
    except Exception as e:
        logger.error(f"解析 tar 包失败: {e}")
        return None


def import_tar_to_registry(tar_path: str, target_repo: str, tag: str) -> dict:
    """直接将 docker save 产生的 tar 包导入 Registry 存储

    解析 tar 包结构，提取 config 和 layers，
    构建 V2 manifest 并写入 registry_storage。
    """
    with tarfile.open(tar_path, "r:*") as tar:
        mf = tar.extractfile("manifest.json")
        if not mf:
            raise ValueError("tar 包中找不到 manifest.json")
        entries = json.loads(mf.read())
        if not entries:
            raise ValueError("manifest.json 为空")

        entry = entries[0]
        config_path = entry["Config"]
        layer_paths = entry.get("Layers", [])

        # 1. 存储 config blob
        cf = tar.extractfile(config_path)
        if not cf:
            raise ValueError(f"找不到 config: {config_path}")
        config_data = cf.read()
        config_digest = "sha256:" + hashlib.sha256(config_data).hexdigest()
        storage.store_blob(config_digest, config_data)
        logger.info(f"存储 config: {config_digest[:30]}... ({len(config_data)} bytes)")

        # 2. 存储每个 layer（tar 中的 layer 是未压缩的，需 gzip 压缩后存储）
        layer_descriptors = []
        for lp in layer_paths:
            lf = tar.extractfile(lp)
            if not lf:
                logger.warning(f"跳过缺失 layer: {lp}")
                continue

            raw_data = lf.read()

            # gzip 压缩
            compressed = gzip.compress(raw_data, compresslevel=6)
            layer_digest = "sha256:" + hashlib.sha256(compressed).hexdigest()
            storage.store_blob(layer_digest, compressed)

            layer_descriptors.append({
                "mediaType": "application/vnd.docker.image.rootfs.diff.tar.gzip",
                "size": len(compressed),
                "digest": layer_digest,
            })
            logger.info(f"存储 layer: {layer_digest[:30]}... ({len(compressed)} bytes)")

        # 3. 构建 V2 manifest
        manifest = {
            "schemaVersion": 2,
            "mediaType": "application/vnd.docker.distribution.manifest.v2+json",
            "config": {
                "mediaType": "application/vnd.docker.container.image.v1+json",
                "size": len(config_data),
                "digest": config_digest,
            },
            "layers": layer_descriptors,
        }

        manifest_bytes = json.dumps(manifest, indent=3).encode("utf-8")
        manifest_digest = storage.put_manifest(target_repo, tag, manifest_bytes,
                                               "application/vnd.docker.distribution.manifest.v2+json")

        total_size = len(config_data) + sum(l["size"] for l in layer_descriptors)
        logger.info(f"镜像导入完成: {target_repo}:{tag} digest={manifest_digest[:30]}... 共 {len(layer_descriptors)} 层")

        return {
            "digest": manifest_digest,
            "layers": len(layer_descriptors),
            "size": total_size,
        }
