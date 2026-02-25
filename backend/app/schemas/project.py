from pydantic import BaseModel, field_validator
from typing import Optional, List
from datetime import datetime
import re


class ProjectCreate(BaseModel):
    name: str
    display_name: Optional[str] = None
    description: Optional[str] = None
    label_ids: Optional[List[int]] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not re.match(r'^[a-z0-9][a-z0-9-]*[a-z0-9]$|^[a-z0-9]$', v):
            raise ValueError("项目名称只能包含小写字母、数字和连字符，且不能以连字符开头或结尾")
        if len(v) > 100:
            raise ValueError("项目名称不能超过100个字符")
        return v


class ProjectUpdate(BaseModel):
    display_name: Optional[str] = None
    description: Optional[str] = None
    label_ids: Optional[List[int]] = None


class LabelBrief(BaseModel):
    id: int
    name: str
    color: str

    class Config:
        from_attributes = True


class ProjectResponse(BaseModel):
    id: int
    name: str
    display_name: Optional[str]
    description: Optional[str]
    image_count: int
    labels: List[LabelBrief] = []
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True
