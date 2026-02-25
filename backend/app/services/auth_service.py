import logging
from sqlalchemy import select
from app.database import async_session
from app.models.user import User
from app.auth import hash_password, verify_password
from app.config import get_settings

logger = logging.getLogger(__name__)


async def ensure_admin_exists():
    """确保管理员账号存在，不存在则创建"""
    settings = get_settings()
    async with async_session() as session:
        result = await session.execute(select(User).where(User.username == settings.admin_username))
        user = result.scalar_one_or_none()
        if not user:
            user = User(
                username=settings.admin_username,
                password_hash=hash_password(settings.admin_password),
            )
            session.add(user)
            await session.commit()
            logger.info(f"管理员账号 '{settings.admin_username}' 创建成功")
        else:
            logger.info(f"管理员账号 '{settings.admin_username}' 已存在")


async def authenticate_user(username: str, password: str) -> bool:
    async with async_session() as session:
        result = await session.execute(select(User).where(User.username == username))
        user = result.scalar_one_or_none()
        if not user:
            return False
        return verify_password(password, user.password_hash)


async def change_password(username: str, old_password: str, new_password: str) -> bool:
    async with async_session() as session:
        result = await session.execute(select(User).where(User.username == username))
        user = result.scalar_one_or_none()
        if not user or not verify_password(old_password, user.password_hash):
            return False
        user.password_hash = hash_password(new_password)
        await session.commit()
        return True
