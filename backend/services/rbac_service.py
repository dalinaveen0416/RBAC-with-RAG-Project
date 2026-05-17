"""
RBAC service — per-role document access checks and grants.
Now supports multi-role grants.
"""
import uuid
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from fastapi import HTTPException, status
from backend.models.database_models import (
    Document, DocumentAccess, RoleEnum, User
)
from loguru import logger


class RBACService:

    @staticmethod
    async def grant_access_for_role(
        document_id: str,
        role: RoleEnum,
        can_read: bool,
        can_delete: bool,
        granted_by: str,
        db: AsyncSession,
    ) -> DocumentAccess:
        """Grant or update access for a single role on a document."""
        doc = await db.get(Document, document_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        # Upsert — update if already exists
        result = await db.execute(
            select(DocumentAccess).where(
                and_(
                    DocumentAccess.document_id == document_id,
                    DocumentAccess.role == role,
                )
            )
        )
        existing = result.scalar_one_or_none()

        if existing:
            existing.can_read   = can_read
            existing.can_delete = can_delete
            await db.commit()
            await db.refresh(existing)
            logger.info(f"Access updated: role={role} → doc={document_id}")
            return existing

        access = DocumentAccess(
            id=str(uuid.uuid4()),
            document_id=document_id,
            role=role,
            can_read=can_read,
            can_delete=can_delete,
            granted_by=granted_by,
        )
        db.add(access)
        await db.commit()
        await db.refresh(access)
        logger.info(f"Access granted: role={role} → doc={document_id}")
        return access

    @staticmethod
    async def check_document_access(
        document_id: str,
        user: User,
        db: AsyncSession,
        require_delete: bool = False,
    ) -> bool:
        if user.role == RoleEnum.ADMIN:
            return True

        result = await db.execute(
            select(DocumentAccess).where(
                and_(
                    DocumentAccess.document_id == document_id,
                    DocumentAccess.role == user.role,
                    DocumentAccess.can_read == True,
                )
            )
        )
        access = result.scalar_one_or_none()

        if not access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this document",
            )
        if require_delete and not access.can_delete:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have delete permission for this document",
            )
        return True

    @staticmethod
    async def get_accessible_document_ids(user: User, db: AsyncSession) -> List[str]:
        if user.role == RoleEnum.ADMIN:
            result = await db.execute(select(Document.id))
            return [row[0] for row in result.fetchall()]

        result = await db.execute(
            select(DocumentAccess.document_id).where(
                and_(
                    DocumentAccess.role == user.role,
                    DocumentAccess.can_read == True,
                )
            )
        )
        return [row[0] for row in result.fetchall()]