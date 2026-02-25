"""操作日志写入服务"""
import logging
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.log import OperationLog
from app.database import async_session

logger = logging.getLogger(__name__)


async def write_log(
    action: str,
    resource_type: str = "",
    resource_name: str = "",
    username: str = "",
    detail: str = "",
    ip_address: str = "",
    db: Optional[AsyncSession] = None,
):
    """写入操作日志到数据库

    如果传入 db session 则使用当前事务，否则创建独立 session。
    """
    log_entry = OperationLog(
        username=username,
        action=action,
        resource_type=resource_type,
        resource_name=resource_name,
        detail=detail,
        ip_address=ip_address,
    )

    if db:
        db.add(log_entry)
    else:
        async with async_session() as session:
            session.add(log_entry)
            await session.commit()
