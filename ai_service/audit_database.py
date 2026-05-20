import json
from app.core.clients import supabase_client

def audit_database():
    print("🕵️ Starting Database Introspection...")
    report = []
    report.append("#Smart Campus System: Database Introspection Report")
    report.append(f"**Generated on:** 2026-04-20\n")

    # 1. TABLE ROW COUNTS
    report.append("## 1. Entity Summaries (Row Counts)")
    tables = ["departments", "clubs", "profiles", "venues", "events", "event_budgets", "student_feedback"]
    counts_table = "| Table Name | Row Count |\n| :--- | :--- |\n"
    
    for table in tables:
        res = supabase_client.table(table).select("*", count="exact").limit(1).execute()
        count = res.count if res.count is not None else 0
        counts_table += f"| {table} | {count} |\n"
    
    report.append(counts_table)

    # 2. ROLE DISTRIBUTION
    report.append("\n## 2. User Role Distribution")
    role_res = supabase_client.table("profiles").select("role").execute()
    if role_res.data:
        roles = [r['role'] for r in role_res.data]
        role_counts = {role: roles.count(role) for role in set(roles)}
        role_md = "| Role | Count |\n| :--- | :--- |\n"
        for role, count in sorted(role_counts.items()):
            role_md += f"| {role} | {count} |\n"
        report.append(role_md)

    # 3. EVENT STATUS PIPELINE
    report.append("\n## 3. Event Pipeline Distribution")
    event_res = supabase_client.table("events").select("status").execute()
    if event_res.data:
        statuses = [s['status'] for s in event_res.data]
        status_counts = {status: statuses.count(status) for status in set(statuses)}
        status_md = "| Status | Count |\n| :--- | :--- |\n"
        for status, count in sorted(status_counts.items()):
            status_md += f"| {status} | {count} |\n"
        report.append(status_md)

    # 4. RELATIONAL INTEGRITY SAMPLE (The "Drill Down")
    report.append("\n## 4. Relational Integrity Deep-Dive (Sample)")
    
    # We use 'hod:profiles!departments_hod_id_fkey' to explicitly use the HoD relationship
    dept_res = supabase_client.table("departments") \
        .select("id, name, hod_id, hod:profiles!departments_hod_id_fkey(full_name)") \
        .limit(1).execute()
    
    if dept_res.data:
        dept = dept_res.data[0]
        # Access using the alias 'hod'
        hod_data = dept.get('hod')
        hod_name = hod_data.get('full_name', 'NOT LINKED') if hod_data else 'NOT LINKED'
        
        report.append(f"### Sample Department: {dept['name']}")
        report.append(f"* **HoD:** {hod_name} (ID: {dept['hod_id']})")
        
        # We use 'coordinator:profiles!clubs_coordinator_id_fkey' for the Club relationship
        club_res = supabase_client.table("clubs") \
            .select("name, coordinator_id, coordinator:profiles!clubs_coordinator_id_fkey(full_name)") \
            .eq("department_id", dept['id']) \
            .limit(3).execute()
            
        report.append("\n**Clubs in this Department:**")
        for club in club_res.data:
            coord_data = club.get('coordinator')
            coord_name = coord_data.get('full_name', 'NOT LINKED') if coord_data else 'NOT LINKED'
            report.append(f"* **Club:** {club['name']} | **Coordinator:** {coord_name}")

    # 5. WRITE TO FILE
    with open("../DB_INTROSPECTION_REPORT.md", "w") as f:
        f.write("\n".join(report))
    
    print("Audit complete. File created: DB_INTROSPECTION_REPORT.md")

if __name__ == "__main__":
    audit_database()