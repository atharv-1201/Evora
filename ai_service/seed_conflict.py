import os
from app.core.clients import supabase_client

def seed_and_trigger_conflict():
    print("Initiating Smart Conflict Test Sequence...")

    # 1. Fetch our previous event from the DB
    old_event_res = supabase_client.table("events").select("id, department_id, club_id").eq("title", "Next-Gen AI Compute Hackathon").execute()
    if not old_event_res.data:
        print("Previous event not found!")
        return
    old_event = old_event_res.data[0]

    # 2. Create a Dummy Venue
    try:
        venue_res = supabase_client.table("venues").insert({
            "name": "Advanced Data Science Lab",
            "capacity": 200
        }).execute()
        venue_id = venue_res.data[0]['id']
        print(f"Created Venue: Advanced Data Science Lab ({venue_id})")
    except Exception as e:
        # If exists, fetch it
        v = supabase_client.table("venues").select("id").eq("name", "Advanced Data Science Lab").execute()
        venue_id = v.data[0]['id']
        print(f"Fetched existing Venue: Advanced Data Science Lab ({venue_id})")

    # 3. Update the old event to have this venue AND set it to a state that conflicts 
    # The previous event is currently COORDINATOR_APPROVED. The conflict engine looks for events that have passed the coordinator
    supabase_client.table("events").update({
        "venue_id": venue_id,
        "status": "PENDING_DEPARTMENT"
    }).eq("id", old_event["id"]).execute()
    print("Updated First Event with Venue and set status to active (PENDING_DEPARTMENT).")

    # 4. Create a SECOND dummy event that overlaps
    # First event is 2026-05-15T09:00:00Z to 2026-05-16T18:00:00Z
    # Second event will be 2026-05-15T12:00:00Z to 2026-05-15T15:00:00Z
    new_event_res = supabase_client.table("events").insert({
        "club_id": old_event["club_id"],
        "department_id": old_event["department_id"],
        "venue_id": venue_id,
        "title": "Machine Learning Workshop (CONFLICT!)",
        "start_time": "2026-05-15T12:00:00Z",
        "end_time": "2026-05-15T15:00:00Z",
        "status": "DRAFT" # DRAFT state before we route it
    }).execute()
    new_event_id = new_event_res.data[0]['id']
    print(f"\n--- SEEDED CONFLICTING EVENT ---")
    print(f"Title: Machine Learning Workshop (CONFLICT!)")
    print(f"NEW EVENT ID: {new_event_id}")
    print("--------------------------------")

if __name__ == "__main__":
    seed_and_trigger_conflict()
