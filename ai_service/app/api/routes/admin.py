from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.core.clients import supabase_client
from app.services.certificate_engine import generate_approval_certificate

router = APIRouter()

class AdminReviewRequest(BaseModel):
    event_id: str
    action: str  # "APPROVE" or "REJECT"
    approved_amount: Optional[float] = None
    feedback: Optional[str] = None

@router.get("/queue")
async def get_admin_queue():
    """
    Fetches DEPARTMENT_APPROVED events and routes them into Fast-Track or Audit lanes
    based on budget thresholds (< 20,000 INR) and club reliability (> 8.0).
    """
    try:
        response = supabase_client.table("events") \
            .select("id, title, status, clubs(name, historical_reliability_score), departments(name), event_budgets(requested_dept_funds)") \
            .eq("status", "DEPARTMENT_APPROVED") \
            .execute()
        
        fast_track = []
        audit = []

        for ev in response.data:
            club = ev.get("clubs", {})
            dept = ev.get("departments", {})
            
            # Safely parse the budget join
            budget_data = ev.get("event_budgets")
            if isinstance(budget_data, list) and len(budget_data) > 0:
                budget = budget_data[0]
            elif isinstance(budget_data, dict):
                budget = budget_data
            else:
                budget = {"requested_dept_funds": 0}

            req_funds = budget.get("requested_dept_funds", 0)
            score = club.get("historical_reliability_score", 0)

            event_payload = {
                "event_id": ev["id"],
                "title": ev["title"],
                "club_name": club.get("name"),
                "department_name": dept.get("name"),
                "requested_funds": req_funds,
                "reliability_score": score
            }

            # Lane Evaluation Logic
            if req_funds <= 20000 and score >= 8.0:
                fast_track.append(event_payload)
            else:
                audit.append(event_payload)

        return {
            "status": "success",
            "fast_track": fast_track, 
            "executive_audit": audit
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch queue: {str(e)}")

@router.post("/review")
async def process_admin_review(request: AdminReviewRequest):
    """
    Processes the final executive decision. If approved, it sets the final budget,
    transitions the event to APPROVED_READY, and generates the Official Grant PDF.
    """
    action = request.action.upper()
    
    if action not in ["APPROVE", "REJECT"]:
        raise HTTPException(status_code=400, detail="Invalid action.")
        
    if action == "REJECT" and not request.feedback:
        raise HTTPException(status_code=400, detail="Feedback is required when requesting a revision.")

    try:
        # 1. Fetch Event Context for the Certificate
        ev_res = supabase_client.table("events") \
            .select("title, clubs(name), departments(name), event_budgets(requested_dept_funds)") \
            .eq("id", request.event_id) \
            .execute()
            
        if not ev_res.data:
            raise HTTPException(status_code=404, detail="Event not found.")
            
        ev_data = ev_res.data[0]
        club_name = ev_data.get("clubs", {}).get("name", "Unknown Club")
        dept_name = ev_data.get("departments", {}).get("name", "Unknown Dept")
        
        budget_data = ev_data.get("event_budgets")
        if isinstance(budget_data, list) and len(budget_data) > 0:
            budget = budget_data[0]
        else:
            budget = budget_data if budget_data else {"requested_dept_funds": 0}
            
        req_funds = budget.get("requested_dept_funds", 0)

        # 2. Handle State & Financial Updates
        if action == "APPROVE":
            # Fast-Track auto-adopts the requested amount if no specific override is passed
            final_budget = request.approved_amount if request.approved_amount is not None else req_funds
            
            # Inject Negotiated Budget
            supabase_client.table("event_budgets").update({
                "approved_budget_total": final_budget
            }).eq("event_id", request.event_id).execute()
            
            # Transition Event State
            supabase_client.table("events").update({
                "status": "APPROVED_READY",
                "admin_feedback": request.feedback
            }).eq("id", request.event_id).execute()
            
            # Trigger Immutable PDF Certificate Generation
            cert_path = generate_approval_certificate(
                event_id=request.event_id,
                title=ev_data["title"],
                club_name=club_name,
                dept_name=dept_name,
                approved_budget=final_budget
            )
            
            return {
                "status": "success", 
                "message": "Event APPROVED. State transitioned to APPROVED_READY.", 
                "final_budget": final_budget,
                "certificate_path": cert_path
            }
            
        else: # REJECT
            supabase_client.table("events").update({
                "status": "REVISION_REQUESTED",
                "admin_feedback": request.feedback
            }).eq("id", request.event_id).execute()
            
            return {"status": "success", "message": "Event sent back for revision."}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Review processing failed: {str(e)}")
