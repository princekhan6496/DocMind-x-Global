"""
Dynamic Audit Pipeline (LLM-first)
OCR → LLM Extraction → Store → Anomaly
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
        # 1. Preprocessing
        await document_service.update_status(db, doc_id, "preprocessing")
        await db.commit()
        pages = await _run_preprocessing(file_bytes, file_ext)

        # 2. OCR
        await document_service.update_status(db, doc_id, "ocr")
        await db.commit()
        ocr_result = await _run_ocr(doc_id, pages, db)

        # 3. LLM Extraction (CORE CHANGE 🔥)
        await document_service.update_status(db, doc_id, "understanding")
        await db.commit()
        structured = await _run_llm_extraction(ocr_result)

        await document_service.save_fields(db, doc_id, structured)
        await db.commit()

        # 4. Anomaly Detection (optional for now)
        await document_service.update_status(db, doc_id, "anomaly")
        await db.commit()
        anomalies = await _run_anomaly_detection(doc_id, structured, db)

        await document_service.save_anomalies(db, doc_id, anomalies)
        await db.commit()

        # DONE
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
    result = await ocr_service.run(pages)

    from sqlalchemy import select
    from app.models.document import Document

    r = await db.execute(select(Document).where(Document.id == doc_id))
    doc = r.scalar_one_or_none()

    if doc:
        doc.ocr_engine = result.engine
        doc.page_count = len(result.pages)
        doc.ocr_text_preview = result.pages[0].full_text[:500] if result.pages else ""

    return result


# 🔥 NEW: LLM Extraction
async def _run_llm_extraction(ocr_result):
    from app.ml.llm_extraction_service import extract_with_llm

    full_text = "\n".join([p.full_text for p in ocr_result.pages])
    return await extract_with_llm(full_text)


# 🔥 NEW: Simple anomaly (expand later)
async def _run_anomaly_detection(doc_id, structured, db):
    anomalies = []

    if structured.get("amount_paid") and structured.get("amount_sanctioned"):
        if structured["amount_paid"] > structured["amount_sanctioned"]:
            anomalies.append({
                "type": "Overpayment",
                "doc_id": structured.get("document_id")
            })

    return anomalies