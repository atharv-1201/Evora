from datetime import datetime
from app.core.clients import supabase_client

def check_venue_conflicts(event_id: str, venue_id: str, start_time: str, end_time: str):
    """
    Scans the database for active events overlapping at the same venue.
    Returns: (has_conflict: bool, conflict_details: dict | None)
    """
    if not venue_id:
        return False, None

    # 1. Fetch active events at the same venue (ignoring DRAFT or REJECTED states)
    active_states = ["PENDING_DEPARTMENT", "DEPARTMENT_APPROVED", "PENDING_ADMIN", "APPROVED_READY", "ACTIVE"]
    response = supabase_client.table("events") \
        .select("id, title, start_time, end_time, status") \
        .eq("venue_id", venue_id) \
        .neq("id", event_id) \
        .in_("status", active_states) \
        .execute()

    if not response.data:
        return False, None

    # 2. Parse new event times (handling ISO 8601 strings)
    try:
        new_start = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
        new_end = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
    except ValueError:
        return False, None

    # 3. Calculate Overlaps
    conflicting_events = []
    for ev in response.data:
        ev_start = datetime.fromisoformat(ev["start_time"].replace("Z", "+00:00"))
        ev_end = datetime.fromisoformat(ev["end_time"].replace("Z", "+00:00"))

        # Time overlap formula: (Start A < End B) and (End A > Start B)
        if new_start < ev_end and new_end > ev_start:
            conflicting_events.append({
                "event_id": ev["id"],
                "title": ev["title"],
                "status": ev["status"]
            })

    if conflicting_events:
        return True, {"conflicts_with": conflicting_events, "conflict_count": len(conflicting_events)}
    
    return False, None
