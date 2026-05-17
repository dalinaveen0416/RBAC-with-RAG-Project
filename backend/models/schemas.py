"""
Pydantic schemas — updated for enterprise RBAC flow.
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, field_validator
from backend.models.database_models import RoleEnum


# ─── Auth (login only — no public register) ───────────────────────────────────

class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str


class TokenData(BaseModel):
    user_id: Optional[str] = None
    username: Optional[str] = None
    role: Optional[str] = None


# ─── User ─────────────────────────────────────────────────────────────────────

class CreateUserRequest(BaseModel):
    """Used by Admin/HR to onboard new users — replaces public registration."""
    email: EmailStr
    username: str
    password: str
    role: RoleEnum = RoleEnum.EMPLOYEE
    full_name: Optional[str] = None
    department: Optional[str] = None

    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v

    @field_validator("username")
    @classmethod
    def username_valid(cls, v):
        if len(v) < 3:
            raise ValueError("Username must be at least 3 characters")
        return v.lower().strip()


class UserResponse(BaseModel):
    id: str
    email: str
    username: str
    full_name: Optional[str]
    department: Optional[str]
    role: RoleEnum
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    department: Optional[str] = None
    is_active: Optional[bool] = None
    role: Optional[RoleEnum] = None


# ─── Document ─────────────────────────────────────────────────────────────────

class DocumentResponse(BaseModel):
    id: str
    filename: str
    original_name: str
    file_type: str
    file_size: int
    description: Optional[str]
    uploaded_by: str
    is_processed: bool
    chunk_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentAccessCreate(BaseModel):
    """Multi-role access grant — one request grants multiple roles at once."""
    document_id: str
    roles: List[RoleEnum]           # ← List, not single role
    can_read: bool = True
    can_delete: bool = False


class DocumentAccessResponse(BaseModel):
    id: str
    document_id: str
    role: RoleEnum
    can_read: bool
    can_delete: bool
    granted_at: datetime

    model_config = {"from_attributes": True}


# ─── Query ────────────────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str
    top_k: int = 4

    @field_validator("question")
    @classmethod
    def not_empty(cls, v):
        if not v.strip():
            raise ValueError("Question cannot be empty")
        return v.strip()


class QueryResponse(BaseModel):
    answer: str
    sources: List[str]
    confidence: float
    query_id: str


class QueryLogResponse(BaseModel):
    id: str
    query: str
    response: Optional[str]
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Audit ────────────────────────────────────────────────────────────────────

class AuditLogResponse(BaseModel):
    id: str
    actor_id: str
    action: str
    target_type: Optional[str]
    target_id: Optional[str]
    details: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}