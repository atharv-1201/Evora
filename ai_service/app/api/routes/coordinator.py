from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.core.clients import supabase_client
from app.services.conflict_engine import check_venue_conflicts

router = APIRouter()

class CoordinatorReviewRequest(BaseModel):
    event_id: str
    action: str  # Must be "APPROVE" or "REJECT"
    feedback: Optional[str] = None

@router.post("/review")
async def coordinator_review(request: CoordinatorReviewRequest):
    event_id = request.event_id
    action = request.action.upper()
    feedback = request.feedback

    if action not in ["APPROVE", "REJECT"]:
        raise HTTPException(status_code=400, detail="Invalid action.")
    if action == "REJECT" and not feedback:
        raise HTTPException(status_code=400, detail="Feedback is required for revisions.")

    try:
        # Fetch current event data needed for conflict scan
        ev_res = supabase_client.table("events").select("title, venue_id, start_time, end_time").eq("id", event_id).execute()
        if not ev_res.data:
            raise HTTPException(status_code=404, detail="Event not found.")
        ev_data = ev_res.data[0]

        if action == "APPROVE":
            # 1. Run the Smart Conflict Engine
            has_conflict, details = check_venue_conflicts(
                event_id, 
                ev_data.get("venue_id"), 
                ev_data.get("start_time"), 
                ev_data.get("end_time")
            )

            # 2. Push to HoD with or without Red Flags
            update_data = {
                "status": "PENDING_DEPARTMENT",
                "coordinator_feedback": feedback,
                "has_venue_conflict": has_conflict,
                "conflict_details": details
            }
        else:
            # Route back to Club Lead
            update_data = {
                "status": "REVISION_REQUESTED",
                "coordinator_feedback": feedback,
                "has_venue_conflict": False,
                "conflict_details": None
            }

        # Execute Database Commit
        supabase_client.table("events").update(update_data).eq("id", event_id).execute()

        response_payload = {
            "status": "success",
            "message": f"Event {action.lower()}d and routed successfully.",
            "new_status": update_data["status"],
            "event_id": event_id
        }

        if action == "APPROVE" and has_conflict:
            response_payload["alert"] = "SEVERE RED FLAG: Venue conflict detected. Passed to HoD for manual arbitration."
            response_payload["conflict_details"] = details
            
            # MUTUAL CONFLICT TAGGING: Retroactively flag the older events
            for old_ev in details["conflicts_with"]:
                old_id = old_ev["event_id"]
                old_res = supabase_client.table("events").select("conflict_details").eq("id", old_id).execute()
                if old_res.data:
                    curr_details = old_res.data[0].get("conflict_details") or {"conflicts_with": [], "conflict_count": 0}
                    
                    # Avoid appending duplicates if reviewed multiple times
                    existing_ids = [c.get("event_id") for c in curr_details["conflicts_with"]]
                    if event_id not in existing_ids:
                        curr_details["conflicts_with"].append({
                            "event_id": event_id,
                            "title": ev_data.get("title", f"Event {event_id}"),
                            "status": update_data["status"]
                        })
                        curr_details["conflict_count"] = len(curr_details["conflicts_with"])
                        
                        supabase_client.table("events").update({
                            "has_venue_conflict": True,
                            "conflict_details": curr_details
                        }).eq("id", old_id).execute()

        return response_payload

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database update failed: {str(e)}")
