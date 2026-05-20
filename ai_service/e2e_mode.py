import time
import requests
from datetime import datetime, timedelta
from fpdf import FPDF
from app.core.clients import supabase_client

API_BASE = "http://localhost:8000/api/v1"

def generate_and_upload_pdf(event_id, title, budget):
    """Generates a dummy PDF proposal and uploads it to Supabase."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    text = f"EVENT PROPOSAL: {title}\n\nOverview: A technical event for Aerospace students.\nBudget Requested: {budget} INR for materials, compute, and catering.\nRisks: Standard operational hazards. Mitigated via safety briefings."
    pdf.multi_cell(0, 10, text=text)
    
    filename = f"temp_{event_id}.pdf"
    pdf.output(filename)
    
    with open(filename, "rb") as f:
        path = f"{event_id}/proposal.pdf"
        supabase_client.storage.from_("event_files").upload(path, f, file_options={"upsert": "true"})
        
    supabase_client.table("event_documents").insert({
        "event_id": event_id,
        "doc_type": "PROPOSAL",
        "storage_path": path
    }).execute()
    
    import os
    os.remove(filename)

def run_e2e_pipeline():
    print("INITIATING GOD-MODE E2E PIPELINE...")

    # --- 1. SETUP & DEPARTMENT TARGETING ---
    dept_name = "Aerospace Engineering"
    dept_res = supabase_client.table("departments").select("id").eq("name", dept_name).execute()
    dept_id = dept_res.data[0]['id']
    
    clubs_res = supabase_client.table("clubs").select("id").eq("department_id", dept_id).limit(2).execute()
    club_1, club_2 = clubs_res.data[0]['id'], clubs_res.data[1]['id']
    
    venues_res = supabase_client.table("venues").select("id").limit(2).execute()
    venue_A, venue_B = venues_res.data[0]['id'], venues_res.data[1]['id']

    # --- 2. TIME TRAVEL SEEDING (2025) ---
    print("\n1. Seeding 2025 Historical Data...")
    past_events = []
    for i in range(3):
        res = supabase_client.table("events").insert({
            "title": f"Aerospace Legacy Event 2025 - {i}",
            "club_id": club_1 if i < 2 else club_2,
            "department_id": dept_id,
            "venue_id": venue_A,
            "start_time": "2025-05-10T09:00:00Z",
            "end_time": "2025-05-10T18:00:00Z",
            "status": "REIMBURSED_CLOSED"
        }).execute()
        past_id = res.data[0]['id']
        past_events.append(past_id)
        
        # Add past budgets and feedback
        supabase_client.table("event_budgets").insert({
            "event_id": past_id, "proposed_budget_total": 20000, "actual_expense_total": 21000
        }).execute()
        supabase_client.table("student_feedback").insert([
            {"event_id": past_id, "rating": 5, "review_text": "Excellent!"},
            {"event_id": past_id, "rating": 4, "review_text": "Good, but delayed."}
        ]).execute()

    # --- 3. CURRENT SEEDING (2026) WITH CONFLICTS ---
    print("\n2. Generating 2026 Proposals & Uploading PDFs...")
    # Event 1 & 2 will overlap in Venue A. Event 3 is safe in Venue B.
    base_time = datetime.utcnow() + timedelta(days=30)
    
    current_data = [
        {"title": "Aerospace Drone Expo 2026", "club_id": club_1, "venue_id": venue_A, "start": base_time, "end": base_time + timedelta(hours=8), "budget": 25000, "series": past_events[0]},
        {"title": "Propulsion Seminar 2026", "club_id": club_2, "venue_id": venue_A, "start": base_time + timedelta(hours=2), "end": base_time + timedelta(hours=5), "budget": 15000, "series": past_events[1]}, # CONFLICT
        {"title": "CAD Design Workshop 2026", "club_id": club_1, "venue_id": venue_B, "start": base_time + timedelta(days=1), "end": base_time + timedelta(days=1, hours=4), "budget": 10000, "series": past_events[2]}
    ]

    current_events = []
    for data in current_data:
        res = supabase_client.table("events").insert({
            "title": data["title"], "club_id": data["club_id"], "department_id": dept_id, "venue_id": data["venue_id"],
            "start_time": data["start"].isoformat() + "Z", "end_time": data["end"].isoformat() + "Z",
            "status": "DRAFT", "series_id": data["series"]
        }).execute()
        ev_id = res.data[0]['id']
        current_events.append({"id": ev_id, "title": data["title"]})
        
        supabase_client.table("event_budgets").insert({
            "event_id": ev_id, "proposed_budget_total": data["budget"], "requested_dept_funds": data["budget"]
        }).execute()
        
        generate_and_upload_pdf(ev_id, data["title"], data["budget"])

    # --- 4. API DOMINATION ---
    print("\n3. Hitting FastAPI Endpoints...")
    
    print("-> Triggering Phase 1: AI Document Synthesis (This takes a moment)...")
    for ev in current_events:
        res = requests.post(f"{API_BASE}/events/synthesize-proposal", json={"event_id": ev["id"]})
        print(f"   [{ev['title']}] Synthesis: {res.json().get('status')}")

    print("\n-> Triggering Phase 2 (Pillar 1): Coordinator Approval & Conflict Engine...")
    for ev in current_events:
        res = requests.post(f"{API_BASE}/coordinator/review", json={"event_id": ev["id"], "action": "APPROVE", "feedback": "Approved by Coordinator."})
        json_resp = res.json()
        print(f"   [{ev['title']}] Status: {json_resp.get('new_status')}")
        if "alert" in json_resp:
            print(f"       {json_resp['alert']}")

    print("\n-> Triggering Phase 2 (Pillar 2): HoD Arbitration & Review...")
    # HoD Logic: Approves Expo (0) and Workshop (2). Rejects Seminar (1) due to conflict.
    actions = [
        {"id": current_events[0]["id"], "title": current_events[0]["title"], "action": "APPROVE", "feedback": "Flagship event approved. Priority given."},
        {"id": current_events[1]["id"], "title": current_events[1]["title"], "action": "REJECT", "feedback": "Venue conflict with Drone Expo. Please reschedule."},
        {"id": current_events[2]["id"], "title": current_events[2]["title"], "action": "APPROVE", "feedback": "Workshop approved. Clean schedule."}
    ]
    
    for act in actions:
        res = requests.post(f"{API_BASE}/department/review", json={"event_id": act["id"], "action": act["action"], "feedback": act["feedback"]})
        print(f"   [{act['title']}] HoD Action: {res.json().get('new_status')}")

    # --- 5. THE GRAND FINALE ---
    print("\n4. Pillar 3 GenAI Master Report Synthesis...")
    res = requests.post(f"{API_BASE}/department/generate-report", json={"department_id": dept_id})
    final_data = res.json()
    
    print("\n========================================================")
    print("E2E PIPELINE COMPLETED SUCCESSFULLY!")
    print(f"Events included in final report: {final_data.get('events_included')}")
    print(f"Total Funds Requested: {final_data.get('total_requested_funds')} INR")
    print(f"PDF Securely Stored At: {final_data.get('storage_path')}")
    print("========================================================\n")

if __name__ == "__main__":
    run_e2e_pipeline()
