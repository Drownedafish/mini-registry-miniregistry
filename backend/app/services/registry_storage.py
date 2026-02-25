"""内嵌 Docker Registry V2 存储引擎

实现 Docker Distribution 兼容的文件系统存储布局，
支持 docker push/pull 标准操作。
"""
import hashlib
import json
import logging
import os
import shutil
import uuid
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

REGISTRY_DATA_DIR = "/data/registry"


def _ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def blob_path(digest: str) -> str:
    """获取 blob 文件路径 — sha256:xxx → /data/registry/blobs/sha256/xx/xxx/data"""
    algo, hex_digest = digest.split(":", 1)
    return os.path.join(REGISTRY_DATA_DIR, "blobs", algo, hex_digest[:2], hex_digest, "data")


def repo_dir(name: str) -> str:
    return os.path.join(REGISTRY_DATA_DIR, "repositories", name)


def tag_link_path(name: str, tag: str) -> str:
    return os.path.join(repo_dir(name), "_manifests", "tags", tag, "current", "link")


def revision_link_dir(name: str, digest: str) -> str:
    algo, hex_digest = digest.split(":", 1)
    return os.path.join(repo_dir(name), "_manifests", "revisions", algo, hex_digest)


def upload_dir(upload_uuid: str) -> str:
    return os.path.join(REGISTRY_DATA_DIR, "_uploads", upload_uuid)


# ---- Blob 操作 ----

def blob_exists(digest: str) -> bool:
    return os.path.isfile(blob_path(digest))


def get_blob_size(digest: str) -> int:
    p = blob_path(digest)
    return os.path.getsize(p) if os.path.isfile(p) else 0


def read_blob(digest: str) -> Optional[bytes]:
    p = blob_path(digest)
    if not os.path.isfile(p):
        return None
    with open(p, "rb") as f:
        return f.read()


def store_blob(digest: str, data: bytes) -> str:
    """存储 blob 数据，返回路径"""
    p = blob_path(digest)
    _ensure_dir(os.path.dirname(p))
    with open(p, "wb") as f:
        f.write(data)
    return p


def delete_blob(digest: str) -> bool:
    p = blob_path(digest)
    if os.path.isfile(p):
        os.unlink(p)
        return True
    return False


# ---- Upload 操作 ----

def start_upload() -> str:
    """开始上传，返回 upload UUID"""
    uid = str(uuid.uuid4())
    d = upload_dir(uid)
    _ensure_dir(d)
    # 创建空数据文件
    with open(os.path.join(d, "data"), "wb"):
        pass
    return uid


def append_upload(upload_uuid: str, data: bytes, offset: int = 0) -> int:
    """追加上传数据，返回当前总大小"""
    d = upload_dir(upload_uuid)
    data_path = os.path.join(d, "data")
    if not os.path.isfile(data_path):
        raise FileNotFoundError(f"Upload {upload_uuid} not found")

    with open(data_path, "ab") as f:
        f.write(data)
    return os.path.getsize(data_path)


def complete_upload(upload_uuid: str, digest: str) -> bool:
    """完成上传，将数据移动到 blob 存储"""
    d = upload_dir(upload_uuid)
    data_path = os.path.join(d, "data")
    if not os.path.isfile(data_path):
        return False

    # 校验 digest
    with open(data_path, "rb") as f:
        content = f.read()

    computed = "sha256:" + hashlib.sha256(content).hexdigest()
    if computed != digest:
        logger.warning(f"Digest 不匹配: 期望 {digest}, 实际 {computed}")
        # 某些客户端可能发送不含前缀的 digest
        if not digest.startswith("sha256:"):
            digest = "sha256:" + digest

    # 存储 blob
    store_blob(digest if digest.startswith("sha256:") else computed, content)

    # 清理上传目录
    shutil.rmtree(d, ignore_errors=True)
    return True


def get_upload_size(upload_uuid: str) -> int:
    data_path = os.path.join(upload_dir(upload_uuid), "data")
    return os.path.getsize(data_path) if os.path.isfile(data_path) else 0


def cancel_upload(upload_uuid: str):
    d = upload_dir(upload_uuid)
    shutil.rmtree(d, ignore_errors=True)


# ---- Manifest 操作 ----

def get_manifest(name: str, reference: str) -> Optional[tuple]:
    """获取 manifest，返回 (content_bytes, digest, content_type) 或 None

    reference 可以是 tag 名或 digest。
    """
    digest = reference
    if not reference.startswith("sha256:"):
        # 是 tag，解析为 digest
        link = tag_link_path(name, reference)
        if not os.path.isfile(link):
            return None
        with open(link, "r") as f:
            digest = f.read().strip()

    content = read_blob(digest)
    if content is None:
        return None

    # 解析 content type
    try:
        manifest = json.loads(content)
        ct = manifest.get("mediaType", "application/vnd.docker.distribution.manifest.v2+json")
    except Exception:
        ct = "application/vnd.docker.distribution.manifest.v2+json"

    return (content, digest, ct)


def put_manifest(name: str, reference: str, content: bytes, content_type: str) -> str:
    """存储 manifest，返回 digest"""
    digest = "sha256:" + hashlib.sha256(content).hexdigest()

    # 存储为 blob
    store_blob(digest, content)

    # 写入 revision link
    rev_dir = revision_link_dir(name, digest)
    _ensure_dir(rev_dir)
    with open(os.path.join(rev_dir, "link"), "w") as f:
        f.write(digest)

    # 如果 reference 是 tag，写入 tag link
    if not reference.startswith("sha256:"):
        link = tag_link_path(name, reference)
        _ensure_dir(os.path.dirname(link))
        with open(link, "w") as f:
            f.write(digest)

    # 确保 layer links 存在
    try:
        manifest = json.loads(content)
        layers = manifest.get("layers", [])
        config = manifest.get("config")
        if config:
            layers.append(config)
        for layer in layers:
            layer_digest = layer.get("digest", "")
            if layer_digest:
                algo, hex_d = layer_digest.split(":", 1)
                layer_link_dir = os.path.join(repo_dir(name), "_layers", algo, hex_d)
                _ensure_dir(layer_link_dir)
                with open(os.path.join(layer_link_dir, "link"), "w") as f:
                    f.write(layer_digest)
    except Exception:
        pass

    return digest


def delete_manifest(name: str, digest: str) -> bool:
    """删除 manifest（通过 digest）"""
    # 删除所有指向该 digest 的 tag
    tags_dir = os.path.join(repo_dir(name), "_manifests", "tags")
    if os.path.isdir(tags_dir):
        for tag in os.listdir(tags_dir):
            link = tag_link_path(name, tag)
            if os.path.isfile(link):
                with open(link, "r") as f:
                    if f.read().strip() == digest:
                        shutil.rmtree(os.path.dirname(os.path.dirname(link)), ignore_errors=True)

    # 删除 revision
    rev_dir = revision_link_dir(name, digest)
    shutil.rmtree(rev_dir, ignore_errors=True)

    # 如果仓库已无任何 tag，清理整个仓库目录
    if not list_tags(name):
        _cleanup_empty_repo(name)

    return True


def delete_tag(name: str, tag: str) -> bool:
    """删除指定 tag（仅该 tag，不影响同 digest 的其他 tag）"""
    tag_dir = os.path.join(repo_dir(name), "_manifests", "tags", tag)
    if os.path.isdir(tag_dir):
        shutil.rmtree(tag_dir, ignore_errors=True)
        logger.info(f"已删除 tag 目录: {name}:{tag}")

    # 如果仓库已无任何 tag，清理整个仓库目录
    if not list_tags(name):
        _cleanup_empty_repo(name)
    return True


def delete_repository(name: str) -> bool:
    """彻底删除整个仓库目录"""
    d = repo_dir(name)
    if os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
        logger.info(f"已删除仓库存储目录: {name}")
    return True


def _cleanup_empty_repo(name: str):
    """清理已无 tag 的仓库目录"""
    d = repo_dir(name)
    if os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
        logger.info(f"仓库 {name} 已无 tag，清理存储目录")


# ---- Catalog 操作 ----

def list_repositories() -> list[str]:
    """列出所有仓库"""
    repos_dir = os.path.join(REGISTRY_DATA_DIR, "repositories")
    if not os.path.isdir(repos_dir):
        return []

    result = []
    # 遍历所有目录层级，找到包含 _manifests 的仓库路径
    for root, dirs, files in os.walk(repos_dir):
        if "_manifests" in dirs:
            rel = os.path.relpath(root, repos_dir)
            result.append(rel)
            dirs.remove("_manifests")
        # 排除内部目录
        dirs[:] = [d for d in dirs if not d.startswith("_")]

    return sorted(result)


def list_tags(name: str) -> list[str]:
    """列出仓库所有 tag"""
    tags_dir = os.path.join(repo_dir(name), "_manifests", "tags")
    if not os.path.isdir(tags_dir):
        return []
    return sorted([
        d for d in os.listdir(tags_dir)
        if os.path.isdir(os.path.join(tags_dir, d))
    ])


def get_disk_usage() -> int:
    """获取 Registry 磁盘使用量"""
    total = 0
    for dirpath, _, filenames in os.walk(REGISTRY_DATA_DIR):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if os.path.isfile(fp):
                total += os.path.getsize(fp)
    return total


def garbage_collect() -> dict:
    """垃圾回收：删除不再被任何 manifest 引用的 blob"""
    referenced_digests = set()
    repos = list_repositories()

    # 收集所有 manifest 引用的 blob
    for repo in repos:
        tags = list_tags(repo)
        for tag in tags:
            result = get_manifest(repo, tag)
            if not result:
                continue
            content, digest, _ = result
            referenced_digests.add(digest)

            try:
                manifest = json.loads(content)
                config = manifest.get("config", {})
                if config.get("digest"):
                    referenced_digests.add(config["digest"])
                for layer in manifest.get("layers", []):
                    if layer.get("digest"):
                        referenced_digests.add(layer["digest"])
            except Exception:
                pass

    # 遍历 blobs 目录，删除未引用的
    blobs_dir = os.path.join(REGISTRY_DATA_DIR, "blobs", "sha256")
    deleted_count = 0
    freed_bytes = 0

    if os.path.isdir(blobs_dir):
        for prefix in os.listdir(blobs_dir):
            prefix_dir = os.path.join(blobs_dir, prefix)
            if not os.path.isdir(prefix_dir):
                continue
            for hex_digest in os.listdir(prefix_dir):
                full_digest = f"sha256:{hex_digest}"
                if full_digest not in referenced_digests:
                    data_file = os.path.join(prefix_dir, hex_digest, "data")
                    if os.path.isfile(data_file):
                        freed_bytes += os.path.getsize(data_file)
                    shutil.rmtree(os.path.join(prefix_dir, hex_digest), ignore_errors=True)
                    deleted_count += 1

    return {
        "deleted_blobs": deleted_count,
        "freed_bytes": freed_bytes,
    }
