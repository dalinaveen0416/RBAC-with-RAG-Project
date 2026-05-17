from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.database.db import get_db
from backend.models.database_models import User, QueryLog
from backend.models.schemas import QueryRequest, QueryResponse, QueryLogResponse
from backend.auth.dependencies import get_current_user
from backend.services.rag_service import RAGService
from typing import List

router = APIRouter(prefix="/api/query", tags=["RAG Query"])


@router.post("/", response_model=QueryResponse)
async def query_documents(
    request: QueryRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Main RAG endpoint — RBAC-filtered semantic search + LLM answer."""
    svc = RAGService()
    return await svc.query(request, current_user, db)


@router.get("/history", response_model=List[QueryLogResponse])
async def query_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns the current user's query history."""
    result = await db.execute(
        select(QueryLog)
        .where(QueryLog.user_id == current_user.id)
        .order_by(QueryLog.created_at.desc())
        .limit(50)
    )
    return result.scalars().all()