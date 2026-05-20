import os
from fpdf import FPDF
from app.core.clients import supabase_client

def seed_test_event():
    print("Initiating seeding sequence...")

    # 1. Ensure the Storage Bucket Exists
    try:
        supabase_client.storage.create_bucket("event_files")
        print("Created 'event_files' bucket.")
    except Exception as e:
        print("Bucket 'event_files' already exists or caught error:", e)

    # 2. Create Dummy Department & Club
    dept_res = supabase_client.table("departments").insert({
        "name": "School of Computing Technologies - AI Dept"
    }).execute()
    dept_id = dept_res.data[0]['id']

    club_res = supabase_client.table("clubs").insert({
        "name": "Neural Network Developers Club", 
        "department_id": dept_id
    }).execute()
    club_id = club_res.data[0]['id']

    # 3. Create Dummy Event
    event_res = supabase_client.table("events").insert({
        "club_id": club_id,
        "department_id": dept_id,
        "title": "Next-Gen AI Compute Hackathon",
        "start_time": "2026-05-15T09:00:00Z",
        "end_time": "2026-05-16T18:00:00Z",
        "status": "DRAFT"
    }).execute()
    event_id = event_res.data[0]['id']

    # 4. Generate a Dummy PDF Proposal
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    
    proposal_text = """
    EVENT PROPOSAL: Next-Gen AI Compute Hackathon
    
    1. Event Overview:
    A 36-hour intensive hackathon focused on building scalable machine learning pipelines. We are expecting 150 participants from the engineering department.
    
    2. Financial Summary:
    Total Requested Budget: 45,000 INR.
    Breakdown: 
    - 20,000 INR for high-compute cloud GPU instances.
    - 15,000 INR for catering and midnight snacks.
    - 10,000 INR for prize pool and physical trophies.
    
    3. Risk & Mitigation:
    Risk: High network latency and unexpected cloud billing spikes.
    Mitigation: Pre-allocated cloud credits and local fallback servers. Fire extinguishers will be placed near all high-voltage power strips in the lab.
    
    4. Operational Needs:
    We require exclusive access to the Advanced Data Science Lab and continuous high-speed internet allocation for the duration of the event.
    """
    
    pdf.multi_cell(0, 10, text=proposal_text)
    pdf.output("dummy_proposal.pdf")

    # 5. Upload PDF to Supabase Storage
    with open("dummy_proposal.pdf", "rb") as f:
        path = f"{event_id}/proposal.pdf"
        supabase_client.storage.from_("event_files").upload(path, f)

    # 6. Link Document in Database
    supabase_client.table("event_documents").insert({
        "event_id": event_id,
        "doc_type": "PROPOSAL",
        "storage_path": path
    }).execute()

    # Cleanup local file
    os.remove("dummy_proposal.pdf")

    print("\n--- SEEDING COMPLETE ---")
    print(f"YOUR DUMMY EVENT ID IS: {event_id}")
    print("------------------------\n")

if __name__ == "__main__":
    seed_test_event()
