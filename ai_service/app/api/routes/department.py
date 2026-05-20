import io
import markdown
from datetime import datetime
from xhtml2pdf import pisa
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.core.clients import supabase_client, gemini_client

router = APIRouter()

@router.get("/historical-context/{event_id}")
async def get_historical_context(event_id: str):
    try:
        # 1. Fetch base event info and club reliability score via Supabase Join
        ev_res = supabase_client.table("events") \
            .select("series_id, club_id, clubs(name, historical_reliability_score)") \
            .eq("id", event_id) \
            .execute()
            
        if not ev_res.data:
            raise HTTPException(status_code=404, detail="Event not found.")
            
        ev_data = ev_res.data[0]
        club_data = ev_data.get("clubs", {})
        series_id = ev_data.get("series_id")
        
        payload = {
            "club_name": club_data.get("name"),
            "club_reliability_score": club_data.get("historical_reliability_score"),
            "previous_event": None
        }

        # 2. If it's part of a series, aggregate last year's data
        if series_id:
            # Fetch past budget performance
            budget_res = supabase_client.table("event_budgets") \
                .select("proposed_budget_total, actual_expense_total") \
                .eq("event_id", series_id) \
                .execute()
            
            # Fetch past student feedback and calculate average
            feedback_res = supabase_client.table("student_feedback") \
                .select("rating") \
                .eq("event_id", series_id) \
                .execute()
            
            past_budget = budget_res.data[0] if budget_res.data else None
            
            avg_rating = None
            if feedback_res.data:
                ratings = [r["rating"] for r in feedback_res.data if r.get("rating")]
                if ratings:
                    avg_rating = round(sum(ratings) / len(ratings), 1)

            payload["previous_event"] = {
                "series_id": series_id,
                "financials": past_budget,
                "average_student_rating": avg_rating
            }

        return {
            "status": "success",
            "data": payload
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Context aggregation failed: {str(e)}")

class HodReviewRequest(BaseModel):
    event_id: str
    action: str  # Must be "APPROVE" or "REJECT"
    feedback: Optional[str] = None

@router.post("/review")
async def department_hod_review(request: HodReviewRequest):
    event_id = request.event_id
    action = request.action.upper()
    feedback = request.feedback

    # 1. Input Validation
    if action not in ["APPROVE", "REJECT"]:
        raise HTTPException(status_code=400, detail="Invalid action. Must be APPROVE or REJECT.")

    if action == "REJECT" and not feedback:
        raise HTTPException(status_code=400, detail="Feedback is strictly required when requesting a revision.")

    try:
        # 2. Determine State Transition
        new_status = "DEPARTMENT_APPROVED" if action == "APPROVE" else "REVISION_REQUESTED"
        
        # We store the HoD's feedback in the 'admin_feedback' column as per schema
        update_data = {
            "status": new_status,
            "admin_feedback": feedback
        }

        # 3. Database Commit
        update_response = supabase_client.table("events").update(update_data).eq("id", event_id).execute()

        if not update_response.data:
            raise HTTPException(status_code=404, detail="Event not found or database update failed.")

        return {
            "status": "success",
            "message": f"Event {action.lower()}d successfully by Department HoD.",
            "new_status": new_status,
            "event_id": event_id
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database update failed: {str(e)}")

class ReportRequest(BaseModel):
    department_id: str

@router.post("/generate-report")
async def generate_department_report(request: ReportRequest):
    try:
        # 1. Fetch Department Name for the PDF Title
        dept_res = supabase_client.table("departments").select("name").eq("id", request.department_id).execute()
        if not dept_res.data:
            raise HTTPException(status_code=404, detail="Department not found.")
        
        raw_dept_name = dept_res.data[0]["name"]
        clean_dept_name = raw_dept_name.replace(" ", "_").replace("/", "_").replace("-", "_")

        # 2. Fetch all DEPARTMENT_APPROVED events
        events_res = supabase_client.table("events") \
            .select("id, title, ai_initiation_summary, event_budgets(requested_dept_funds, proposed_budget_total)") \
            .eq("department_id", request.department_id) \
            .eq("status", "DEPARTMENT_APPROVED") \
            .execute()

        if not events_res.data:
            raise HTTPException(status_code=404, detail="No approved events found for this department to report on.")

        # 3. Format the raw data pipeline for Gemini
        compiled_text = f"Here is the portfolio of approved events for the {raw_dept_name}:\n\n"
        total_requested_funds = 0

        for ev in events_res.data:
            budget_data = ev.get("event_budgets")
            if isinstance(budget_data, list) and len(budget_data) > 0:
                budget = budget_data[0]
            elif isinstance(budget_data, dict):
                budget = budget_data
            else:
                budget = {"requested_dept_funds": 0, "proposed_budget_total": 0}

            req_funds = budget.get("requested_dept_funds", 0)
            total_requested_funds += req_funds

            compiled_text += f"--- EVENT: {ev['title']} ---\n"
            compiled_text += f"Requested Dept Funds: {req_funds} INR\n"
            compiled_text += f"AI Summary: {ev.get('ai_initiation_summary', 'No summary available.')}\n\n"

        compiled_text += f"--- TOTAL DEPARTMENT FUNDS REQUESTED: {total_requested_funds} INR ---\n"

        # 4. Gemini 2.5 Pro Synthesis
        system_instruction = """
        You are a highly strategic University Department Head. Your task is to synthesize a 'Departmental Strategy & Financial Request Report' for the College Administrator.
        Format your response in clean, professional Markdown. 
        Structure:
        # Departmental Strategy & Financial Request
        ## 1. Executive Summary
        ## 2. Financial Overview
        ## 3. Event Highlights
        Base all financial numbers and event facts strictly on the provided text.
        """

        response = gemini_client.models.generate_content(
            model='gemini-2.5-pro',
            contents=compiled_text,
            config={'system_instruction': system_instruction, 'temperature': 0.3}
        )
        report_markdown = response.text

        # 5. Convert Markdown -> HTML -> PDF
        # Wrapping the markdown in basic HTML tags for xhtml2pdf to parse correctly
        html_content = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Helvetica, sans-serif; font-size: 12px; line-height: 1.5; color: #333; }}
                h1 {{ color: #1a365d; border-bottom: 1px solid #ccc; padding-bottom: 5px; }}
                h2 {{ color: #2b6cb0; margin-top: 20px; }}
                p {{ margin-bottom: 10px; }}
                li {{ margin-bottom: 5px; }}
            </style>
        </head>
        <body>
            {markdown.markdown(report_markdown)}
        </body>
        </html>
        """

        pdf_buffer = io.BytesIO()
        pisa_status = pisa.CreatePDF(html_content, dest=pdf_buffer)
        
        if pisa_status.err:
            raise Exception("PDF compilation failed during HTML to PDF conversion.")

        # 6. Upload PDF to Supabase Storage
        pdf_bytes = pdf_buffer.getvalue()
        date_str = datetime.now().strftime('%Y%m%d')
        file_name = f"{clean_dept_name}_Strategy_Report_{date_str}.pdf"
        storage_path = f"reports/{request.department_id}/{file_name}"

        supabase_client.storage.from_("event_files").upload(
            path=storage_path,
            file=pdf_bytes,
            file_options={"content-type": "application/pdf", "upsert": "true"}
        )

        events_included = [ev['title'] for ev in events_res.data]

        return {
            "status": "success",
            "message": "Strategic report generated, converted to PDF, and stored securely.",
            "file_name": file_name,
            "storage_path": storage_path,
            "events_included": events_included,
            "total_requested_funds": total_requested_funds,
            "report_markdown": report_markdown
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Report generation failed: {str(e)}")
