from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class LabelCreate(BaseModel):
    name: str
    color: Optional[str] = "#409EFF"
    description: Optional[str] = None


class LabelUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None
    description: Optional[str] = None


class LabelResponse(BaseModel):
    id: int
    name: str
    color: str
    description: Optional[str]
    project_count: int = 0
    created_at: Optional[datetime]

    class Config:
        from_attributes = True
