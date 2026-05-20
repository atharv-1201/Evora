import os
import random
from app.core.clients import supabase_client

def seed_historical_context():
    print("Initiating Historical Context Seeding...")

    # 1. Fetch current Hackathon event
    current_res = supabase_client.table("events").select("id, club_id, department_id, venue_id").eq("title", "Next-Gen AI Compute Hackathon").execute()
    if not current_res.data:
        print("Current event not found. Make sure you ran seed_dummy.py.")
        return
    current_event = current_res.data[0]
    club_id = current_event["club_id"]

    
    supabase_client.table("clubs").update({
        "historical_reliability_score": 8.5
    }).eq("id", club_id).execute()
    print("Set Club Reliability Score to 8.5")

    # 3. Create the Past Event (2025 Edition)
    past_event_res = supabase_client.table("events").insert({
        "title": "Next-Gen AI Compute Hackathon (2025)",
        "club_id": club_id,
        "department_id": current_event["department_id"],
        "venue_id": current_event["venue_id"],
        "start_time": "2025-05-15T09:00:00Z",
        "end_time": "2025-05-16T18:00:00Z",
        "status": "APPROVED_READY"
    }).execute()
    past_event_id = past_event_res.data[0]["id"]
    print(f"Created Historical Event (2025) with ID: {past_event_id}")

    
    supabase_client.table("events").update({
        "series_id": past_event_id
    }).eq("id", current_event["id"]).execute()
    print("Linked current event to past event as a recurring series.")

    
    supabase_client.table("event_budgets").insert({
        "event_id": past_event_id,
        "proposed_budget_total": 45000.0,
        "actual_expense_total": 48000.0 
    }).execute()
    print("Injected past financial performance (budget: 40k, actual: 41.5k).")

    
    feedback_payloads = [
        {"event_id": past_event_id, "rating": 5, "review_text": "Amazing compute resources!"},
        {"event_id": past_event_id, "rating": 4, "review_text": "Great, but pizza ran out."},
        {"event_id": past_event_id, "rating": 5, "review_text": "Best hackathon ever."},
        {"event_id": past_event_id, "rating": 3, "review_text": "Wifi dropped a few times."}
    ]
    supabase_client.table("student_feedback").insert(feedback_payloads).execute()
    print("Injected mock student feedback (Average should be around 4.25).")

    print("\n--- HISTORICAL SEEDING COMPLETE ---")
    print(f"Current Event ID: {current_event['id']}")
    print(f"Test URL: http://localhost:8000/api/v1/department/historical-context/{current_event['id']}")
    print("-----------------------------------")

if __name__ == "__main__":
    seed_historical_context()
