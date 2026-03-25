"""
LLM-Based Extraction Service (Dynamic Audit System)

- No LayoutLM
- No rule-based extraction
- Fully dynamic using LLM
- Supports multilingual documents
"""

from __future__ import annotations

import json
import structlog
from typing import List, Dict, Any

from openai import OpenAI
from app.core.config import settings
from app.schemas.document import OCRResult

log = structlog.get_logger()

# ✅ Initialize OpenAI client properly
client = OpenAI(api_key=settings.OPENAI_API_KEY)


class ExtractionService:
    """
    LLM-based extraction service.
    """

    async def extract(
        self,
        ocr_result: OCRResult,
        pages: list,
        doc_type: str = "unknown",
    ) -> List[Dict[str, Any]]:

        try:
            llm_result = await self._extract_llm(ocr_result)

            if not isinstance(llm_result, dict):
                raise ValueError("Invalid LLM response format")

            return [
                {
                    "field_name": key,
                    "raw_value": str(value),
                    "normalized_value": str(value),
                    "confidence": 0.95,
                    "source_page": 1,
                    "source_bbox": None,
                    "extraction_method": "llm",
                }
                for key, value in llm_result.items()
                if value not in [None, "", "null"]
            ]

        except Exception as e:
            log.error("llm_extraction_failed", error=str(e))
            return []

    async def _extract_llm(self, ocr_result: OCRResult) -> Dict[str, Any]:
        """
        Core LLM extraction logic.
        """

        # Combine OCR text safely
        full_text = "\n".join(
            [p.full_text for p in ocr_result.pages[:5] if p.full_text]
        )

        # Prevent huge input
        full_text = full_text[:12000]

        prompt = f"""
You are an AI audit document analyzer used in a municipal corporation.

Your job:
1. Understand the document
2. Identify document type
3. Extract structured financial data

IMPORTANT:
- Documents may be in ANY format
- Field names vary:
    bill no / voucher id / ref no → document_id
    total / net payable / amount → amount_total
- Support Hindi, Marathi, English
- Understand meaning, NOT keywords

Return ONLY valid JSON.

Schema:
{{
  "document_type": "",
  "document_id": "",
  "date": "",
  "vendor_name": "",
  "amount_total": null,
  "amount_paid": null,
  "amount_sanctioned": null,
  "reference_id": "",
  "notes": ""
}}

Document:
{full_text}
"""

        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a strict JSON generator."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0,
            )

            content = response.choices[0].message.content.strip()

        except Exception as e:
            log.error("openai_call_failed", error=str(e))
            raise

        # ✅ Clean markdown if present
        if content.startswith("```"):
            content = content.replace("```json", "").replace("```", "").strip()

        # ✅ Parse JSON safely
        try:
            parsed = json.loads(content)
        except Exception:
            log.error("json_parse_failed", raw_output=content)
            raise ValueError("Invalid JSON from LLM")

        return parsed


# Singleton
extraction_service = ExtractionService()