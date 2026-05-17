"""
Document routes — upload restricted to admin/hr/finance.
Access grant now accepts multiple roles at once.
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.database.db import get_db
from backend.models.database_models import User, Document, RoleEnum
from backend.models.schemas import (
    DocumentResponse, DocumentAccessCreate, DocumentAccessResponse
)
from backend.auth.dependencies import (
    get_current_user, require_admin, require_uploader
)
from backend.services.document_service import DocumentService
from backend.services.rbac_service import RBACService

router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    # ← Only admin, hr, finance — employees CANNOT upload
    current_user: User = Depends(require_uploader),
    db: AsyncSession = Depends(get_db),
):
    return await DocumentService.upload_document(file, description, current_user, db)


@router.get("/", response_model=List[DocumentResponse])
async def list_accessible_documents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns only documents the user's role can access."""
    accessible_ids = await RBACService.get_accessible_document_ids(current_user, db)
    if not accessible_ids:
        return []
    result = await db.execute(
        select(Document).where(Document.id.in_(accessible_ids))
    )
    return result.scalars().all()


@router.delete("/{doc_id}", status_code=204)
async def delete_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await RBACService.check_document_access(
        doc_id, current_user, db, require_delete=True
    )
    await DocumentService.delete_document(doc_id, db)


# ─── Multi-Role Access Grant (admin only) ─────────────────────────────────────

@router.post("/access", response_model=List[DocumentAccessResponse], status_code=201)
async def grant_multi_role_access(
    payload: DocumentAccessCreate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """
    Grant access to multiple roles in a single request.
    Duplicate role assignments are updated, not duplicated.
    """
    if not payload.roles:
        raise HTTPException(status_code=400, detail="At least one role required")

    results = []
    for role in payload.roles:
        access = await RBACService.grant_access_for_role(
            document_id=payload.document_id,
            role=role,
            can_read=payload.can_read,
            can_delete=payload.can_delete,
            granted_by=current_user.id,
            db=db,
        )
        results.append(access)
    return results


@router.get("/{doc_id}/access", response_model=List[DocumentAccessResponse])
async def get_document_access(
    doc_id: str,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """View all roles that have access to a document."""
    from backend.models.database_models import DocumentAccess
    result = await db.execute(
        select(DocumentAccess).where(DocumentAccess.document_id == doc_id)
    )
    return result.scalars().all()