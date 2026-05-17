"""
Admin routes:
- Create users (Admin → any role, HR → limited roles)
- Manage users (activate/deactivate, change role)
- Audit logs
- Dashboard stats
"""
import uuid, json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List

from backend.database.db import get_db
from backend.models.database_models import User, Document, QueryLog, AuditLog, RoleEnum
from backend.models.schemas import (
    CreateUserRequest, UserResponse, UserUpdate, AuditLogResponse
)
from backend.auth.password import hash_password
from backend.auth.dependencies import (
    get_current_user, require_admin, require_hr_or_above, HR_CREATABLE_ROLES
)

router = APIRouter(prefix="/api/admin", tags=["Admin"])


# ─── Create User (Admin or HR) ────────────────────────────────────────────────

@router.post("/create-user", response_model=UserResponse, status_code=201)
async def create_user(
    payload: CreateUserRequest,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    """
    Admin  → can create any role.
    HR     → can only create: employee, intern, team_lead, manager.
    """
    # HR role restriction
    if (current_user.role == RoleEnum.HR
            and payload.role not in HR_CREATABLE_ROLES):
        raise HTTPException(
            status_code=403,
            detail=f"HR can only create: {[r.value for r in HR_CREATABLE_ROLES]}",
        )

    # Duplicate check
    dup = await db.execute(
        select(User).where(
            (User.email == payload.email) | (User.username == payload.username)
        )
    )
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email or username already exists")

    user = User(
        id=str(uuid.uuid4()),
        email=payload.email,
        username=payload.username,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        full_name=payload.full_name,
        department=payload.department,
        created_by=current_user.id,
    )
    db.add(user)

    # Audit log
    await _audit(db, current_user.id, "CREATE_USER", "user", user.id,
                 {"username": user.username, "role": payload.role.value})

    await db.commit()
    await db.refresh(user)
    return user


# ─── List All Users ───────────────────────────────────────────────────────────

@router.get("/users", response_model=List[UserResponse])
async def list_users(
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    """Admin sees all users. HR sees only non-admin users."""
    query = select(User)
    if current_user.role == RoleEnum.HR:
        query = query.where(User.role != RoleEnum.ADMIN)
    result = await db.execute(query)
    return result.scalars().all()


# ─── Update User ──────────────────────────────────────────────────────────────

@router.patch("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    payload: UserUpdate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    changes = payload.model_dump(exclude_none=True)
    for field, value in changes.items():
        setattr(user, field, value)

    await _audit(db, current_user.id, "UPDATE_USER", "user", user_id,
                 changes)
    await db.commit()
    await db.refresh(user)
    return user


# ─── Deactivate / Activate User ───────────────────────────────────────────────

@router.patch("/users/{user_id}/toggle-active", response_model=UserResponse)
async def toggle_active(
    user_id: str,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own account")

    user.is_active = not user.is_active
    action = "ACTIVATE_USER" if user.is_active else "DEACTIVATE_USER"
    await _audit(db, current_user.id, action, "user", user_id, {})
    await db.commit()
    await db.refresh(user)
    return user


# ─── Dashboard Stats ──────────────────────────────────────────────────────────

@router.get("/stats")
async def dashboard_stats(
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    users_count = (await db.execute(select(func.count(User.id)))).scalar()
    docs_count  = (await db.execute(select(func.count(Document.id)))).scalar()
    query_count = (await db.execute(select(func.count(QueryLog.id)))).scalar()

    # Users per role
    role_rows = await db.execute(
        select(User.role, func.count(User.id)).group_by(User.role)
    )
    role_dist = {row[0].value: row[1] for row in role_rows.fetchall()}

    # Active vs inactive
    active_count   = (await db.execute(
        select(func.count(User.id)).where(User.is_active == True)
    )).scalar()

    return {
        "total_users":     users_count,
        "active_users":    active_count,
        "inactive_users":  users_count - active_count,
        "total_documents": docs_count,
        "total_queries":   query_count,
        "users_by_role":   role_dist,
    }


# ─── Audit Logs ───────────────────────────────────────────────────────────────

@router.get("/audit-logs", response_model=List[AuditLogResponse])
async def get_audit_logs(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AuditLog).order_by(AuditLog.created_at.desc()).limit(200)
    )
    return result.scalars().all()


# ─── Helper ───────────────────────────────────────────────────────────────────

async def _audit(
    db: AsyncSession,
    actor_id: str,
    action: str,
    target_type: str,
    target_id: str,
    details: dict,
):
    log = AuditLog(
        id=str(uuid.uuid4()),
        actor_id=actor_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=json.dumps(details),
    )
    db.add(log)