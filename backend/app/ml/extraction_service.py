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

from app.schemas.document import OCRResult

log = structlog.get_logger()


class ExtractionService:
    """
    LLM-based extraction service.

    Converts raw OCR text into structured audit schema.
    Handles:
    - Different formats
    - Different field names
    - Multiple languages (Hindi, Marathi, English)
    """

    async def extract(
        self,
        ocr_result: OCRResult,
        pages: list,
        doc_type: str = "unknown",
    ) -> List[Dict[str, Any]]:
        """
        Main extraction entry point.
        """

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
                if value is not None and value != ""
            ]

        except Exception as e:
            log.error("llm_extraction_failed", error=str(e))
            return []

    async def _extract_llm(self, ocr_result: OCRResult) -> Dict[str, Any]:
        """
        Core LLM extraction logic.
        """

        import openai

        # Combine OCR text
        full_text = "\n".join(
            [page.full_text for page in ocr_result.pages[:5]]
        )

        prompt = f"""
You are an AI audit document analyzer used in a municipal corporation.

Your job:
- Read the document text carefully
- Understand what type of document it is
- Extract key financial and audit-related information
- Map everything into a STANDARD JSON schema

IMPORTANT:
- Documents may be in ANY format
- Field names may vary:
    bill no / voucher id / ref no → document_id
    total / net payable / amount → amount_total
- Handle Hindi, Marathi, English
- Understand meaning, NOT exact words

Return ONLY JSON (no explanation)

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

        response = openai.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are a precise audit extraction AI."},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
        )

        content = response.choices[0].message.content.strip()

        # 🔥 Safety: clean response
        if content.startswith("```"):
            content = content.replace("```json", "").replace("```", "").strip()

        try:
            parsed = json.loads(content)
        except Exception as e:
            log.error("json_parse_failed", raw_output=content)
            raise ValueError("LLM returned invalid JSON") from e

        return parsed


# Singleton instance
extraction_service = ExtractionService()