"""
FastAPI auth dependencies — updated for 7-level role hierarchy.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.database.db import get_db
from backend.auth.jwt_handler import decode_token
from backend.models.database_models import User, RoleEnum

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    token_data = decode_token(token)
    if not token_data or not token_data.user_id:
        raise exc

    result = await db.execute(select(User).where(User.id == token_data.user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise exc
    return user


def require_role(*roles: RoleEnum):
    async def _check(current_user: User = Depends(get_current_user)):
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required: {[r.value for r in roles]}",
            )
        return current_user
    return _check


# ── Convenience role guards ───────────────────────────────────────────────────

# Admin only
require_admin = require_role(RoleEnum.ADMIN)

# Admin + HR
require_hr_or_above = require_role(RoleEnum.ADMIN, RoleEnum.HR)

# Admin + HR + Finance (can upload docs)
require_uploader = require_role(
    RoleEnum.ADMIN, RoleEnum.HR, RoleEnum.FINANCE
)

# Admin + HR + Finance + Manager + Team Lead (can view reports)
require_manager_or_above = require_role(
    RoleEnum.ADMIN, RoleEnum.HR, RoleEnum.FINANCE,
    RoleEnum.MANAGER, RoleEnum.TEAM_LEAD,
)

# Roles HR is allowed to create
HR_CREATABLE_ROLES = {
    RoleEnum.EMPLOYEE,
    RoleEnum.INTERN,
    RoleEnum.TEAM_LEAD,
    RoleEnum.MANAGER,
}