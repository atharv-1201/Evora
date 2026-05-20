import io
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from pypdf import PdfReader
from app.core.clients import supabase_client, gemini_client

router = APIRouter()

class EventInitiationRequest(BaseModel):
    event_id: str

@router.post("/synthesize-proposal")
async def synthesize_event_proposal(request: EventInitiationRequest):
    event_id = request.event_id
    
    try:
        # 1. Fetch document paths from the database
        docs_response = supabase_client.table("event_documents") \
            .select("storage_path, doc_type") \
            .eq("event_id", event_id) \
            .execute()
            
        if not docs_response.data:
            raise HTTPException(status_code=404, detail="No documents found for this event.")

        # 2. Download and extract text from all PDFs
        extracted_text = ""
        for doc in docs_response.data:
            path = doc["storage_path"]
            doc_type = doc["doc_type"]
            
            # Assuming files are in a bucket named 'event_files'
            file_response = supabase_client.storage.from_("event_files").download(path)
            
            # Parse PDF bytes
            pdf_file = io.BytesIO(file_response)
            reader = PdfReader(pdf_file)
            text = f"\n--- DOCUMENT TYPE: {doc_type} ---\n"
            for page in reader.pages:
                text += page.extract_text() + "\n"
            
            extracted_text += text

        # 3. Gemini 3.1 Pro Synthesis
        system_instruction = """
        You are a highly experienced University Administrator. Your task is to review raw event proposal documents (Budget, Risk Assessment, Marketing Plan) and synthesize them into a concise, professional 1-page 'Event Initiation Summary Report' for the Faculty Coordinator.
        
        Strictly format your response with the following headers:
        - **Event Overview:** (Core objective and expected scale)
        - **Financial Summary:** (Total requested budget and major expense categories)
        - **Risk & Mitigation:** (Key operational/safety risks and planned defenses)
        - **Operational Needs:** (Specific venues, equipment, or approvals required)
        
        Keep the tone formal, objective, analytical, and highly structured. Do not hallucinate.Do not invent information; rely strictly on the provided text.
        """
        
        response = gemini_client.models.generate_content(
            model='gemini-2.5-pro',
            contents=extracted_text,
            config={'system_instruction': system_instruction, 'temperature': 0.2}
        )
        
        ai_summary = response.text

        # 4. Database Commit: Save Summary and Update State Machine
        update_response = supabase_client.table("events").update({
            "ai_initiation_summary": ai_summary,
            "status": "PENDING_COORDINATOR"
        }).eq("id", event_id).execute()

        return {
            "status": "success",
            "message": "Event proposal successfully synthesized and routed to Coordinator.",
            "event_id": event_id,
            "summary_preview": ai_summary[:200] + "..."
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")
