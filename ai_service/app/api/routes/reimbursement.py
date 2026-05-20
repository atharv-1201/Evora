import uuid
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from app.services.ocr_engine import extract_receipt_data
from app.core.clients import supabase_client

router = APIRouter()

@router.post("/upload-receipt")
async def upload_receipt(
    event_id: str = Form(...),
    file: UploadFile = File(...)
):
    """
    Ingests a raw receipt image, performs OCR via Gemini Vision,
    stores the image in Supabase, and logs the fully structured data.
    """
    # 1. The Sealed Book Guardrail
    event_check = supabase_client.table("events").select("status").eq("id", event_id).execute()

    if not event_check.data:
        raise HTTPException(status_code=404, detail="Event not found.")

    current_status = event_check.data[0]["status"]

    # If the event has already passed the PENDING_VARIANCE_CHECK phase, lock the door.
    if current_status in ["REIMBURSEMENT_PENDING", "REIMBURSED_CLOSED"]:
        raise HTTPException(
            status_code=403, 
            detail=f"Upload rejected. The financial books for this event are sealed (Status: {current_status})."
        )

    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files (JPEG, PNG, WEBP) are supported.")

    try:
        # 1. Read bytes into memory
        image_bytes = await file.read()

        # 2. Extract Data using Gemini Vision
        extracted_data = extract_receipt_data(image_bytes, file.content_type)
        
        # Validate that we at least got an amount
        if not extracted_data.get("total_amount"):
            raise HTTPException(status_code=422, detail="OCR could not confidently extract a total amount. Manual entry required.")

        # 3. Upload raw image to Supabase Storage (Audit Trail)
        file_extension = file.filename.split(".")[-1]
        storage_path = f"receipts/{event_id}/{uuid.uuid4()}.{file_extension}"
        
        supabase_client.storage.from_("event_files").upload(
            path=storage_path,
            file=image_bytes,
            file_options={"content-type": file.content_type}
        )

        # 4. Store structured data in the 'receipts' table mapping all new columns
        receipt_record = {
            "event_id": event_id,
            "vendor_name": extracted_data.get("vendor_name"),
            "receipt_date": extracted_data.get("receipt_date"),
            "total_amount": extracted_data.get("total_amount"),
            "tax_id": extracted_data.get("tax_id"),
            "items_extracted": extracted_data.get("items_extracted", []),
            "requires_manual_review": extracted_data.get("requires_manual_review", False),
            "flag_reason": extracted_data.get("flag_reason"),
            "storage_path": storage_path,
            "status": "PENDING_VARIANCE_CHECK"
        }

        db_res = supabase_client.table("receipts").insert(receipt_record).execute()

        return {
            "status": "success",
            "message": "Receipt digitized, audited, and stored.",
            "extracted_data": db_res.data[0]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR Ingestion Pipeline failed: {str(e)}")

from pydantic import BaseModel

class VarianceRequest(BaseModel):
    event_id: str

@router.post("/calculate-variance")
async def calculate_variance(request: VarianceRequest):
    """
    Phase 3C: The Variance Engine.
    Cross-checks all digitized receipts against the officially approved budget.
    Auto-clears for reimbursement OR flags financial discrepancies and penalizes the club.
    """
    try:
        # 1. Fetch Approved Budget
        budget_res = supabase_client.table("event_budgets").select("approved_budget_total").eq("event_id", request.event_id).execute()
        if not budget_res.data:
            raise HTTPException(status_code=404, detail="Budget record not found.")
        approved_budget = float(budget_res.data[0].get("approved_budget_total") or 0)

        # 2. Sum Digitized Receipts
        receipts_res = supabase_client.table("receipts").select("id, total_amount").eq("event_id", request.event_id).execute()
        total_spent = sum(float(r.get("total_amount") or 0) for r in receipts_res.data)

        variance = approved_budget - total_spent
        is_over_budget = variance < 0

        # 3. Log the Actual Expense Total
        supabase_client.table("event_budgets").update({
            "actual_expense_total": total_spent
        }).eq("event_id", request.event_id).execute()

        # 4. Fetch Club Context
        event_res = supabase_client.table("events").select("club_id").eq("id", request.event_id).execute()
        if not event_res.data:
            raise HTTPException(status_code=404, detail="Event not found.")
        club_id = event_res.data[0]["club_id"]

        club_res = supabase_client.table("clubs").select("historical_reliability_score").eq("id", club_id).execute()
        current_score = float(club_res.data[0].get("historical_reliability_score") or 0)

        # 5. Financial Routing Logic
        if is_over_budget:
            # Overspent: Penalize the club's standing and flag for manual investigation
            new_score = max(0.0, current_score - 1.5)
            
            supabase_client.table("clubs").update({"historical_reliability_score": new_score}).eq("id", club_id).execute()
            supabase_client.table("receipts").update({"status": "VARIANCE_FLAGGED"}).eq("event_id", request.event_id).execute()
            # Push the event into a restricted state
            supabase_client.table("events").update({"status": "REVISION_REQUESTED"}).eq("id", request.event_id).execute()
            
            return {
                "status": "financial_discrepancy",
                "message": f"CRITICAL: Event overspent by {abs(variance)} INR. Receipts flagged for audit. Club reliability penalized.",
                "approved_budget": approved_budget,
                "total_spent": total_spent,
                "variance": variance,
                "new_reliability_score": new_score
            }
        else:
            # Under/On Budget: Reward the club and auto-clear for payout!
            new_score = min(10.0, current_score + 0.5)
            
            supabase_client.table("clubs").update({"historical_reliability_score": new_score}).eq("id", club_id).execute()
            supabase_client.table("receipts").update({"status": "CLEARED_FOR_PAYOUT"}).eq("event_id", request.event_id).execute()
            # Push the event to Finance Queue
            supabase_client.table("events").update({"status": "REIMBURSEMENT_PENDING"}).eq("id", request.event_id).execute()
            
            return {
                "status": "cleared",
                "message": "SUCCESS: Expenses are strictly within the approved budget. All receipts auto-cleared for Finance payout. Club rewarded.",
                "approved_budget": approved_budget,
                "total_spent": total_spent,
                "variance": variance,
                "new_reliability_score": new_score
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Variance Engine failed: {str(e)}")
