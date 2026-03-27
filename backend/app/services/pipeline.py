"""
Dynamic Audit Pipeline (LLM-first)

Supports:
- PDF / Images → OCR
- Excel / CSV → direct parsing
- LLM-based extraction
"""

from __future__ import annotations

import uuid
import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.services.document_service import document_service

settings = get_settings()
log = structlog.get_logger()


async def run_full_pipeline(
    doc_id: uuid.UUID,
    db: AsyncSession,
    file_bytes: bytes,
    file_ext: str = "pdf",
) -> None:
    try:
        # -------------------------
        # 1. PROCESS FILE TYPE
        # -------------------------
        await document_service.update_status(db, doc_id, "processing")
        await db.commit()

        file_ext = file_ext.lower()

        if file_ext in ["pdf", "png", "jpg", "jpeg"]:
            pages = await _run_preprocessing(file_bytes, file_ext)
            ocr_result = await _run_ocr(doc_id, pages, db)

        elif file_ext in ["xlsx", "csv"]:
            ocr_result = await _handle_structured_file(file_bytes, file_ext)

        else:
            raise ValueError(f"Unsupported file type: {file_ext}")

        # -------------------------
        # 2. LLM EXTRACTION
        # -------------------------
        await document_service.update_status(db, doc_id, "understanding")
        await db.commit()

        structured = await _run_llm_extraction(ocr_result)

        await document_service.save_fields(db, doc_id, structured)
        await db.commit()

        # -------------------------
        # 3. DONE
        # -------------------------
        await document_service.update_status(db, doc_id, "done")
        await db.commit()

        log.info("pipeline_complete", doc_id=str(doc_id))

    except Exception as e:
        log.error("pipeline_failed", doc_id=str(doc_id), error=str(e))
        await document_service.update_status(db, doc_id, "failed", error=str(e))
        await db.commit()
        raise


# -------------------------
# SERVICES
# -------------------------

async def _run_preprocessing(file_bytes: bytes, file_ext: str = "pdf") -> list:
    from app.ml.preprocessing_service import preprocessing_service
    return await preprocessing_service.process(file_bytes, file_ext)


async def _run_ocr(doc_id: uuid.UUID, pages: list, db: AsyncSession):
    from app.ml.ocr_service import ocr_service
    result = await ocr_service.run(pages, doc_id)

    from sqlalchemy import select
    from app.models.document import Document

    r = await db.execute(select(Document).where(Document.id == doc_id))
    doc = r.scalar_one_or_none()

    if doc:
        doc.ocr_engine = result.engine
        doc.page_count = len(result.pages)
        doc.ocr_text_preview = (
            result.pages[0].full_text[:500] if result.pages else ""
        )

    return result


# ✅ HANDLE EXCEL / CSV FILES
async def _handle_structured_file(file_bytes: bytes, file_ext: str):
    import pandas as pd
    import io

    if file_ext == "xlsx":
        df = pd.read_excel(io.BytesIO(file_bytes))
    elif file_ext == "csv":
        df = pd.read_csv(io.BytesIO(file_bytes))
    else:
        df = None

    text = df.to_string() if df is not None else ""

    # Fake OCR-like structure
    Page = type("Page", (), {})
    page = Page()
    page.full_text = text

    OCR = type("OCRResult", (), {})
    result = OCR()
    result.pages = [page]

    return result


# -------------------------
# LLM EXTRACTION
# -------------------------

async def _run_llm_extraction(ocr_result):
    from app.ml.llm_extraction_service import extract_with_llm

    full_text = "\n".join(
        [p.full_text for p in ocr_result.pages if p.full_text]
    )

    # limit size to avoid API errors
    full_text = full_text[:12000]

    return await extract_with_llm(full_text)