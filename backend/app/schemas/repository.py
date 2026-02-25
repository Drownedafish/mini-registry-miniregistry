from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class TagResponse(BaseModel):
    id: Optional[int] = None
    name: str
    digest: Optional[str] = None
    size_bytes: int = 0
    architecture: Optional[str] = None
    os: Optional[str] = None
    pull_command: str = ""
    pushed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class RepositoryResponse(BaseModel):
    id: Optional[int] = None
    project_name: str
    name: str
    short_name: str = ""
    description: Optional[str] = None
    tag_count: int = 0
    total_size: int = 0
    pull_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class RetagRequest(BaseModel):
    new_name: str
    new_tag: str
    source_tag: str


class UploadResponse(BaseModel):
    message: str
    repository: Optional[str] = None
    tag: Optional[str] = None
