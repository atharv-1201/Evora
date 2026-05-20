import json
from app.core.clients import gemini_client

def extract_receipt_data(image_bytes: bytes, mime_type: str) -> dict:
    """
    Passes the raw receipt image bytes to Gemini Vision.
    Forces a strict JSON output matching our extended database schema.
    """
    system_instruction = """
    You are a highly precise, automated accounting OCR system.
    Analyze the provided receipt image and extract the financial data.
    You must respond ONLY with a valid JSON object matching this exact schema:
    {
        "vendor_name": "string (or null if unreadable)",
        "receipt_date": "YYYY-MM-DD (or null)",
        "tax_id": "string (or null)",
        "total_amount": float (the final total charged, numbers only),
        "items_extracted": [
            {"description": "string", "quantity": float, "price": float}
        ] (empty array if no line items are visible),
        "requires_manual_review": boolean (set to true ONLY if the image is highly blurry, the total amount is missing, or the line items do not mathematically add up to the total),
        "flag_reason": "string (provide a short explanation if requires_manual_review is true, otherwise null)"
    }
    """
    
    # Package the bytes for Gemini's Multimodal API
    image_part = {
        "inline_data": {
            "mime_type": mime_type,
            "data": image_bytes
        }
    }

    response = gemini_client.models.generate_content(
        model='gemini-2.5-pro',
        contents=[image_part, "Extract the receipt data according to the system instructions."],
        config={
            "system_instruction": system_instruction,
            "temperature": 0.0, 
            "response_mime_type": "application/json" 
        }
    )
    
    return json.loads(response.text)
