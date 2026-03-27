"""
Documents API — simplified (LLM-based system)
"""

from __future__ import annotations
import uuid
import structlog

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Query, UploadFile, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.document import DocumentUploadResponse
from app.services.document_service import document_service
from app.services.pipeline import run_full_pipeline

router = APIRouter(prefix="/documents", tags=["Documents"])
log = structlog.get_logger()


# -------------------------
# UPLOAD
# -------------------------
@router.post("/upload", response_model=DocumentUploadResponse, status_code=201)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    batch_id: str | None = Form(default=None),
    db: AsyncSession = Depends(get_db),
):
    file_bytes = await file.read()

    doc = await document_service.create_document(
        db=db,
        file_bytes=file_bytes,
        original_filename=file.filename or "upload",
        content_type=file.content_type or "application/octet-stream",
        user_id="test-user",   # ✅ TEMP USER
        batch_id=batch_id,
    )
    await db.commit()

    background_tasks.add_task(
        _run_pipeline_bg,
        str(doc.id),
        file_bytes,
        doc.file_type
    )

    return DocumentUploadResponse(
        document_id=doc.id,
        filename=doc.filename,
        file_type=doc.file_type,
        file_size_bytes=doc.file_size_bytes,
        status=doc.status,
        message="Processing started",
    )


# -------------------------
# LIST DOCUMENTS
# -------------------------
@router.get("/")
async def list_documents(
    page: int = Query(default=1),
    per_page: int = Query(default=20),
    db: AsyncSession = Depends(get_db),
):
    docs, total = await document_service.list_documents(
        db=db,
        user_id="test-user",
        page=page,
        per_page=per_page,
    )

    return {
        "items": [_to_list_item(d) for d in docs],
        "total": total,
    }


# -------------------------
# GET DOCUMENT
# -------------------------
@router.get("/{doc_id}")
async def get_document(
    doc_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    doc = await document_service.get_document(db, doc_id, "test-user")

    if not doc:
        raise HTTPException(status_code=404, detail="Not found")

    return _to_detail(doc)


# -------------------------
# STATUS
# -------------------------
@router.get("/{doc_id}/status")
async def get_status(
    doc_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    doc = await document_service.get_document(db, doc_id, "test-user")

    if not doc:
        raise HTTPException(status_code=404, detail="Not found")

    return {
        "status": doc.status,
        "error": doc.error_message,
    }


# -------------------------
# BACKGROUND PIPELINE
# -------------------------
async def _run_pipeline_bg(doc_id_str: str, file_bytes: bytes, file_ext: str):
    from app.core.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        try:
            doc_id = uuid.UUID(doc_id_str)
            await run_full_pipeline(doc_id, db, file_bytes, file_ext)
        except Exception as e:
            log.error("pipeline_error", error=str(e))


# -------------------------
# HELPERS
# -------------------------
def _to_list_item(doc):
    return {
        "id": str(doc.id),
        "filename": doc.filename,
        "status": doc.status,
        "created_at": doc.created_at.isoformat(),
        "field_count": len(doc.fields) if doc.fields else 0,
    }


def _to_detail(doc):
    return {
        "id": str(doc.id),
        "filename": doc.filename,
        "status": doc.status,
        "error": doc.error_message,
        "fields": [
            {
                "field_name": f.field_name,
                "value": f.raw_value,
            }
            for f in (doc.fields or [])
        ],
        "created_at": doc.created_at.isoformat(),
    }