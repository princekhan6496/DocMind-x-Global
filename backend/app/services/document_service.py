"""
Document service — simplified for LLM-first pipeline.

Handles:
- Document creation
- Status updates
- Field storage
- Listing + retrieval
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path

import structlog
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload  # ✅ IMPORTANT FIX

from app.core.cache import cache_delete, cache_get, cache_set
from app.models.document import Document, ExtractedField
from app.services.storage import storage_service

log = structlog.get_logger(__name__)

CACHE_TTL = 300


class DocumentService:

    # -------------------------
    # CREATE DOCUMENT
    # -------------------------
    async def create_document(
        self,
        db: AsyncSession,
        file_bytes: bytes,
        original_filename: str,
        content_type: str,
        user_id: str,
        batch_id: str | None = None,
    ) -> Document:

        error = storage_service.validate_file(original_filename, file_bytes)
        if error:
            raise ValueError(error)

        storage_path, storage_url = await storage_service.upload_file(
            file_bytes, original_filename, user_id, content_type
        )

        doc = Document(
            user_id=user_id,
            filename=Path(storage_path).name,
            original_name=original_filename,
            file_type=Path(original_filename).suffix.lower().lstrip("."),
            file_size_bytes=len(file_bytes),
            storage_path=storage_path,
            storage_url=storage_url,
            status="pending",
            batch_id=batch_id,
        )

        db.add(doc)
        await db.flush()

        log.info("document_created", doc_id=str(doc.id))
        return doc

    # -------------------------
    # GET SINGLE DOCUMENT
    # -------------------------
    async def get_document(
        self, db: AsyncSession, doc_id: uuid.UUID, user_id: str
    ) -> Document | None:

        cache_key = f"doc:{doc_id}"
        if cached := cache_get(cache_key):
            return cached

        result = await db.execute(
            select(Document)
            .options(selectinload(Document.fields))  # ✅ FIX
            .where(
                Document.id == doc_id,
                Document.user_id == user_id,
                Document.is_archived == False,
            )
        )

        doc = result.scalar_one_or_none()

        if doc:
            cache_set(cache_key, doc, ttl_seconds=CACHE_TTL)

        return doc

    # -------------------------
    # LIST DOCUMENTS
    # -------------------------
    async def list_documents(
        self,
        db: AsyncSession,
        user_id: str,
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[Document], int]:

        base_query = select(Document).where(
            Document.user_id == user_id,
            Document.is_archived == False,
        )

        total = (
            await db.execute(
                select(func.count()).select_from(base_query.subquery())
            )
        ).scalar_one()

        result = await db.execute(
            base_query
            .options(selectinload(Document.fields))  # ✅ CRITICAL FIX
            .order_by(Document.created_at.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )

        docs = result.scalars().all()
        return list(docs), total

    # -------------------------
    # UPDATE STATUS
    # -------------------------
    async def update_status(
        self,
        db: AsyncSession,
        doc_id: uuid.UUID,
        status: str,
        error: str | None = None,
    ) -> None:

        result = await db.execute(
            select(Document).where(Document.id == doc_id)
        )
        doc = result.scalar_one_or_none()

        if doc:
            doc.status = status

            if error:
                doc.error_message = error

            if status == "processing":
                doc.processing_started_at = datetime.now(UTC)

            if status in ("done", "failed"):
                doc.processing_completed_at = datetime.now(UTC)

            cache_delete(f"doc:{doc_id}")

    # -------------------------
    # SAVE EXTRACTED FIELDS
    # -------------------------
    async def save_fields(
        self,
        db: AsyncSession,
        doc_id: uuid.UUID,
        fields: dict,
    ) -> list[ExtractedField]:

        # delete old fields
        existing = await db.execute(
            select(ExtractedField).where(
                ExtractedField.document_id == doc_id
            )
        )

        for f in existing.scalars():
            await db.delete(f)

        saved = []

        for key, value in fields.items():
            if value is None:
                continue

            field = ExtractedField(
                document_id=doc_id,
                field_name=key,
                raw_value=str(value),
                normalized_value=str(value),
                confidence=0.95,
                extraction_method="llm",
            )

            db.add(field)
            saved.append(field)

        await db.flush()

        cache_delete(f"doc:{doc_id}")

        return saved

    # -------------------------
    # DASHBOARD STATS
    # -------------------------
    async def get_dashboard_stats(
        self, db: AsyncSession, user_id: str
    ) -> dict:

        cache_key = f"stats:{user_id}"
        if cached := cache_get(cache_key):
            return cached

        total = await db.execute(
            select(func.count(Document.id)).where(
                Document.user_id == user_id
            )
        )

        processed = await db.execute(
            select(func.count(Document.id)).where(
                Document.user_id == user_id,
                Document.status == "done",
            )
        )

        stats = {
            "total_documents": total.scalar_one(),
            "processed_documents": processed.scalar_one(),
        }

        cache_set(cache_key, stats, ttl_seconds=60)

        return stats


document_service = DocumentService()