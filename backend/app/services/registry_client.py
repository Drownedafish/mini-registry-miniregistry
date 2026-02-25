"""封装 Registry 存储交互 — 直接调用本地 registry_storage"""
import json
import logging
from typing import Optional

from app.services import registry_storage as storage

logger = logging.getLogger(__name__)


class RegistryClient:
    """统一的 Registry 访问接口，底层使用本地文件存储"""

    async def check_health(self) -> bool:
        return True

    async def list_repositories(self) -> list[str]:
        return storage.list_repositories()

    async def list_tags(self, name: str) -> list[str]:
        return storage.list_tags(name)

    async def get_manifest(self, name: str, reference: str) -> Optional[dict]:
        result = storage.get_manifest(name, reference)
        if result is None:
            return None
        content, digest, content_type = result
        try:
            manifest = json.loads(content)
        except Exception:
            return None

        return {
            "manifest": manifest,
            "digest": digest,
            "content_type": content_type,
            "size": len(content),
        }

    async def put_manifest(self, name: str, reference: str, manifest: dict, content_type: str) -> bool:
        content = json.dumps(manifest).encode()
        storage.put_manifest(name, reference, content, content_type)
        return True

    async def delete_manifest(self, name: str, digest: str) -> bool:
        return storage.delete_manifest(name, digest)

    async def get_blob_info(self, name: str, digest: str) -> Optional[dict]:
        if storage.blob_exists(digest):
            return {"digest": digest, "size": storage.get_blob_size(digest)}
        return None

    async def get_image_config(self, name: str, config_digest: str) -> Optional[dict]:
        data = storage.read_blob(config_digest)
        if data is None:
            return None
        try:
            return json.loads(data)
        except Exception:
            return None


def get_registry_client() -> RegistryClient:
    return RegistryClient()
