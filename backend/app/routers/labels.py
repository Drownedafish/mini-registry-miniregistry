import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.database import get_db
from app.models.label import Label, ProjectLabel
from app.schemas.label import LabelCreate, LabelUpdate, LabelResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/labels", tags=["标签管理"])


@router.get("", response_model=list[LabelResponse])
async def list_labels(
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    result = await db.execute(select(Label).order_by(Label.name))
    labels = result.scalars().all()

    items = []
    for label in labels:
        count_result = await db.execute(
            select(func.count()).select_from(ProjectLabel).where(ProjectLabel.label_id == label.id)
        )
        count = count_result.scalar() or 0
        resp = LabelResponse.model_validate(label)
        resp.project_count = count
        items.append(resp)

    return items


@router.post("", response_model=LabelResponse, status_code=201)
async def create_label(
    req: LabelCreate,
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    existing = await db.execute(select(Label).where(Label.name == req.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"标签 '{req.name}' 已存在")

    label = Label(name=req.name, color=req.color, description=req.description)
    db.add(label)
    await db.flush()
    await db.refresh(label)
    return LabelResponse.model_validate(label)


@router.put("/{label_id}", response_model=LabelResponse)
async def update_label(
    label_id: int,
    req: LabelUpdate,
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    result = await db.execute(select(Label).where(Label.id == label_id))
    label = result.scalar_one_or_none()
    if not label:
        raise HTTPException(status_code=404, detail="标签不存在")

    if req.name is not None:
        label.name = req.name
    if req.color is not None:
        label.color = req.color
    if req.description is not None:
        label.description = req.description

    await db.flush()
    await db.refresh(label)
    return LabelResponse.model_validate(label)


@router.delete("/{label_id}")
async def delete_label(
    label_id: int,
    db: AsyncSession = Depends(get_db),
    username: str = Depends(get_current_user),
):
    result = await db.execute(select(Label).where(Label.id == label_id))
    label = result.scalar_one_or_none()
    if not label:
        raise HTTPException(status_code=404, detail="标签不存在")

    await db.delete(label)
    return {"message": f"标签 '{label.name}' 已删除"}
