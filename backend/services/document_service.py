"""
Document upload, storage, processing (chunking + embedding → vector store).
"""
import uuid, os, shutil
from typing import Optional
from fastapi import UploadFile, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from backend.models.database_models import Document, User
from backend.config import settings
from backend.services.vector_service import VectorService
from backend.utils.file_utils import extract_text, get_file_extension
from loguru import logger


class DocumentService:

    @staticmethod
    async def upload_document(
        file: UploadFile,
        description: Optional[str],
        uploader: User,
        db: AsyncSession,
    ) -> Document:
        # ── Validate ──────────────────────────────────────────────────────────
        ext = get_file_extension(file.filename)
        if ext not in settings.allowed_extensions_list:
            raise HTTPException(
                status_code=400,
                detail=f"File type '{ext}' not allowed. Allowed: {settings.allowed_extensions_list}",
            )

        content = await file.read()
        if len(content) > settings.max_file_size_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds {settings.MAX_FILE_SIZE_MB} MB limit",
            )

        # ── Persist to disk ───────────────────────────────────────────────────
        os.makedirs(settings.DOCUMENTS_DIR, exist_ok=True)
        doc_id   = str(uuid.uuid4())
        filename = f"{doc_id}.{ext}"
        file_path = os.path.join(settings.DOCUMENTS_DIR, filename)

        with open(file_path, "wb") as f:
            f.write(content)

        # ── DB record ─────────────────────────────────────────────────────────
        document = Document(
            id=doc_id,
            filename=filename,
            original_name=file.filename,
            file_path=file_path,
            file_type=ext,
            file_size=len(content),
            description=description,
            uploaded_by=uploader.id,
            is_processed=False,
        )
        db.add(document)
        await db.commit()
        await db.refresh(document)
        logger.info(f"Document uploaded: {file.filename} by {uploader.username}")

        # ── Process (embed) async ─────────────────────────────────────────────
        await DocumentService._process_document(document, db)
        return document

    @staticmethod
    async def _process_document(document: Document, db: AsyncSession):
        try:
            text = extract_text(document.file_path, document.file_type)
            if not text.strip():
                logger.warning(f"Empty text extracted from {document.filename}")
                return

            vector_svc = VectorService()
            chunk_count = await vector_svc.add_document(
                doc_id=document.id,
                text=text,
                metadata={
                    "doc_id":        document.id,
                    "filename":      document.original_name,
                    "file_type":     document.file_type,
                    "uploaded_by":   document.uploaded_by,
                },
            )
            document.is_processed = True
            document.chunk_count  = chunk_count
            await db.commit()
            logger.info(f"Processed {document.filename}: {chunk_count} chunks")

        except Exception as e:
            logger.error(f"Processing failed for {document.filename}: {e}")

    @staticmethod
    async def delete_document(doc_id: str, db: AsyncSession):
        doc = await db.get(Document, doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        # Remove from vector store
        vector_svc = VectorService()
        await vector_svc.delete_document(doc_id)

        # Remove file from disk
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)

        await db.delete(doc)
        await db.commit()
        logger.info(f"Document deleted: {doc_id}")

    @staticmethod
    async def get_all_documents(db: AsyncSession) -> list[Document]:
        result = await db.execute(select(Document))
        return result.scalars().all()