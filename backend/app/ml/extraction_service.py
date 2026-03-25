import openai
import json

async def extract_with_llm(text: str):
    prompt = f"""
You are an AI audit document analyzer.

Understand the document and extract structured data.

Map ANY format, ANY language into this schema:

{{
  "document_type": "",
  "document_id": "",
  "date": "",
  "vendor_name": "",
  "amount_total": null,
  "amount_paid": null,
  "amount_sanctioned": null,
  "reference_id": ""
}}

Rules:
- "bill no", "voucher id", "ref no" → document_id
- "total", "net payable", "amount" → amount_total
- understand meaning, not exact words

Document:
{text}

Return ONLY JSON.
"""

    response = openai.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )

    return json.loads(response.choices[0].message.content)