"""
SQLAlchemy ORM models — Users, Roles, Documents, DocumentAccess
"""
from datetime import datetime
from sqlalchemy import (
    Column, String, Boolean, DateTime, Integer,
    ForeignKey, Text, Enum as SAEnum
)
from sqlalchemy.orm import relationship
import enum
from backend.database.db import Base


class RoleEnum(str, enum.Enum):
    ADMIN     = "admin"
    HR        = "hr"
    FINANCE   = "finance"
    MANAGER   = "manager"
    TEAM_LEAD = "team_lead"
    EMPLOYEE  = "employee"
    INTERN    = "intern"


class User(Base):
    __tablename__ = "users"

    id              = Column(String(36), primary_key=True, index=True)
    email           = Column(String(255), unique=True, index=True, nullable=False)
    username        = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role            = Column(SAEnum(RoleEnum), default=RoleEnum.EMPLOYEE, nullable=False)
    department      = Column(String(100), nullable=True)   # e.g. "Engineering", "HR"
    full_name       = Column(String(200), nullable=True)
    is_active       = Column(Boolean, default=True)
    created_by      = Column(String(36), ForeignKey("users.id"), nullable=True)  # who created this user
    created_at      = Column(DateTime, default=datetime.utcnow)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    uploaded_documents = relationship("Document", back_populates="uploader")
    query_logs         = relationship("QueryLog", back_populates="user")


class Document(Base):
    __tablename__ = "documents"

    id            = Column(String(36), primary_key=True, index=True)
    filename      = Column(String(255), nullable=False)
    original_name = Column(String(255), nullable=False)
    file_path     = Column(String(500), nullable=False)
    file_type     = Column(String(50), nullable=False)
    file_size     = Column(Integer, nullable=False)
    description   = Column(Text, nullable=True)
    uploaded_by   = Column(String(36), ForeignKey("users.id"), nullable=False)
    is_processed  = Column(Boolean, default=False)
    chunk_count   = Column(Integer, default=0)
    created_at    = Column(DateTime, default=datetime.utcnow)

    # Relationships
    uploader       = relationship("User", back_populates="uploaded_documents")
    access_control = relationship("DocumentAccess", back_populates="document",
                                  cascade="all, delete-orphan")


class DocumentAccess(Base):
    """Maps which roles can access which document — one row per role."""
    __tablename__ = "document_access"

    id          = Column(String(36), primary_key=True, index=True)
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False)
    role        = Column(SAEnum(RoleEnum), nullable=False)
    can_read    = Column(Boolean, default=True)
    can_delete  = Column(Boolean, default=False)
    granted_by  = Column(String(36), ForeignKey("users.id"), nullable=False)
    granted_at  = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="access_control")


class QueryLog(Base):
    __tablename__ = "query_logs"

    id             = Column(String(36), primary_key=True, index=True)
    user_id        = Column(String(36), ForeignKey("users.id"), nullable=False)
    query          = Column(Text, nullable=False)
    response       = Column(Text, nullable=True)
    documents_used = Column(Text, nullable=True)
    status         = Column(String(50), default="success")
    created_at     = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="query_logs")


class AuditLog(Base):
    """Enterprise audit trail for all admin/hr actions."""
    __tablename__ = "audit_logs"

    id          = Column(String(36), primary_key=True, index=True)
    actor_id    = Column(String(36), ForeignKey("users.id"), nullable=False)
    action      = Column(String(100), nullable=False)   # e.g. CREATE_USER, GRANT_ACCESS
    target_type = Column(String(50), nullable=True)     # user | document
    target_id   = Column(String(36), nullable=True)
    details     = Column(Text, nullable=True)            # JSON
    created_at  = Column(DateTime, default=datetime.utcnow)