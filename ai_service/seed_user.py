import os
from app.core.clients import supabase_client

def seed_user():
    print("Initiating Interactive User Seeding Sequence...")

    # Interactive Inputs
    email = input("Enter Email address: ").strip()
    password = input("Enter password: ").strip()
    role = input("Enter role (STUDENT, CLUB_LEAD, COORDINATOR, HOD, ADMIN, DIRECTOR): ").strip().upper()
    full_name = input("Enter full name: ").strip()
    
    dept_id_input = input("Enter department_id (UUID) (or leave blank if not applicable): ").strip()
    club_id_input = input("Enter club_id (UUID) (or leave blank if not applicable): ").strip()

    dept_id = dept_id_input if dept_id_input else None
    club_id = club_id_input if club_id_input else None

    # 1. Create the user in Supabase Auth using Admin API
    try:
        user_res = supabase_client.auth.admin.create_user({
            "email": email,
            "password": password,
            "email_confirm": True
        })
        user_id = user_res.user.id
        print(f"[{email}] Successfully created Auth User with ID: {user_id}")
    except Exception as e:
        print(f"Auth User creation failed: {e}")
        return

    # 2. Insert into Profiles table
    try:
        supabase_client.table("profiles").insert({
            "id": user_id,
            "role": role,
            "full_name": full_name,
            "department_id": dept_id,
            "club_id": club_id
        }).execute()
        print(f"[{full_name}] Profile successfully created with role: {role}.")
    except Exception as e:
        print(f"Profile creation error: {e}")
        return

    # 3. Optional: Link Coordinator to Club (if applicable in schema)
    if role == 'COORDINATOR' and club_id:
        try:
            supabase_client.table("clubs").update({
                "coordinator_id": user_id
            }).eq("id", club_id).execute()
            print(f"Successfully linked {full_name} as the Coordinator for Club ID {club_id}.")
        except Exception as e:
            print(f"Club mapping error: {e}")

    print("\n--- SEEDING COMPLETE ---")
    print(f"Email: {email}")
    print(f"Password: {password}")
    print("------------------------\n")

if __name__ == "__main__":
    seed_user()
