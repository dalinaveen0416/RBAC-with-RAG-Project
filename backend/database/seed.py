"""
Seeds ONLY the default admin user.
All other users must be created by Admin or HR via /api/admin/create-user.
This is the enterprise onboarding entry point.
"""
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.models.database_models import User, RoleEnum
from backend.auth.password import hash_password
from loguru import logger


async def seed_admin(db: AsyncSession):
    result = await db.execute(
        select(User).where(User.username == "admin")
    )
    if result.scalar_one_or_none():
        return  # Already seeded

    admin = User(
        id=str(uuid.uuid4()),
        email="admin@company.com",
        username="admin",
        hashed_password=hash_password("Admin@1234"),
        role=RoleEnum.ADMIN,
        full_name="System Administrator",
        department="IT",
        is_active=True,
    )
    db.add(admin)
    await db.commit()
    logger.info("✅ Default admin seeded — username: admin | password: Admin@1234")
    logger.info("⚠️  Change admin password immediately in production!")