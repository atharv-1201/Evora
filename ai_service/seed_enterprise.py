import time
import uuid
from app.core.clients import supabase_client

UNIVERSITY_DEPARTMENTS = [
    "Aerospace Engineering", "School of Architecture and Interior Design",
    "Automobile Engineering", "Biomedical Engineering", "Biotechnology",
    "Civil Engineering", "Chemical Engineering", "Chemistry",
    "Computational Intelligence", "Computing Technologies",
    "Data Science & Business Systems", "Electronics & Communication Engineering",
    "Electrical & Electronics Engineering", "Electronics & Instrumentation Engineering",
    "Food Technology", "Genetic Engineering", "Language, Culture & Society",
    "Mathematics", "Mechanical Engineering", "Mechatronics Engineering",
    "Networking & Communications", "Physics and Nanotechnology"
]

VENUES = [
    {"name": "Main University Auditorium", "capacity": 1000},
    {"name": "Tech Park Seminar Hall", "capacity": 250},
    {"name": "Advanced Computing Lab 1", "capacity": 60},
    {"name": "Central Library Conference Room", "capacity": 40},
    {"name": "Student Activity Center (SAC)", "capacity": 500},
    {"name": "Innovation Hub Lounge", "capacity": 100},
    {"name": "OAT (Open Air Theatre)", "capacity": 1200},
    {"name": "Indoor Sports Complex", "capacity": 800},
    {"name": "Placement Cell Gallery", "capacity": 150},
    {"name": "Bio-Tech Research Wing", "capacity": 50}
]

CLUB_TYPES = ["Technical Society", "Innovation Cell", "Research Forum", "Coding Club"]

def create_user_hierarchy(email, name, role, dept_id, club_id=None):
    """Creates Auth user and Profile with direct referential integrity."""
    password = "SmartCampus2026!"
    try:
        # 1. Create in auth.users (Admin privilege)
        res = supabase_client.auth.admin.create_user({
            "email": email, "password": password, "email_confirm": True
        })
        u_id = res.user.id
        
        # 2. Create in public.profiles
        supabase_client.table("profiles").insert({
            "id": u_id,
            "role": role,
            "full_name": name,
            "department_id": dept_id,
            "club_id": club_id
        }).execute()
        return u_id
    except Exception as e:
        print(f"User creation skipped/failed for {email}: {e}")
        return None

def run_enterprise_seed():
    print(" Initiating Full-Throttle University Seeding...")

    # 1. Seed Venues
    print("Populating Venues...")
    for v in VENUES:
        supabase_client.table("venues").upsert(v, on_conflict='name').execute()

    import re
    # 2. Iterate Departments
    for dept_name in UNIVERSITY_DEPARTMENTS:
        print(f"--- Processing: {dept_name} ---")
        
        # Create Dept Record
        dept_res = supabase_client.table("departments").upsert({"name": dept_name}, on_conflict='name').execute()
        dept_id = dept_res.data[0]['id']

        # Clean strings for valid emails
        safe_dept = re.sub(r'[^a-zA-Z0-9]', '', dept_name.replace('&', 'and')).lower()

        # Create HoD Profile
        hod_email = f"hod.{safe_dept}@campus.edu"
        hod_id = create_user_hierarchy(hod_email, f"Dr. {safe_dept[:8].capitalize()} HOD", 'HOD', dept_id)
        
        # Link HoD to Dept (Delayed FK)
        if hod_id:
            supabase_client.table("departments").update({"hod_id": hod_id}).eq("id", dept_id).execute()

        # 3. Create 4 Clubs per Department
        for i, c_type in enumerate(CLUB_TYPES):
            # Appending full department name to make club names 100% unique globally
            club_name = f"{dept_name} {c_type}"
            club_res = supabase_client.table("clubs").upsert({
                "name": club_name, 
                "department_id": dept_id,
                "historical_reliability_score": round(random.uniform(7.5, 9.5), 1)
            }, on_conflict='name').execute()
            club_id = club_res.data[0]['id']

            safe_club = re.sub(r'[^a-zA-Z0-9]', '', club_name.replace('&', 'and')).lower()

            # Create Club Coordinator
            coord_email = f"coord.{safe_club}@campus.edu"
            coord_id = create_user_hierarchy(coord_email, f"Prof. {safe_club[:8].capitalize()} Coordinator", 'COORDINATOR', dept_id, club_id)
            
            # Link Coordinator to Club
            if coord_id:
                supabase_client.table("clubs").update({"coordinator_id": coord_id}).eq("id", club_id).execute()

            # Create 2 Club Leads
            for j in range(1, 3):
                lead_email = f"lead{j}.{safe_club}@campus.edu"
                create_user_hierarchy(lead_email, f"Student Lead {j} - {club_name}", 'CLUB_LEAD', dept_id, club_id)

    print("\n ENTERPRISE SEEDING COMPLETE.")
    print("Hierarchy: Dept -> HOD -> Clubs -> Coordinators -> Leads.")
    print("All dummy accounts password: SmartCampus2026!")

if __name__ == "__main__":
    import random
    run_enterprise_seed()
