import io
import markdown
from datetime import datetime
from xhtml2pdf import pisa
from app.core.clients import supabase_client, gemini_client

def generate_approval_certificate(event_id: str, title: str, club_name: str, dept_name: str, approved_budget: float) -> str:
    """
    Generates an official PDF certificate using Gemini and uploads it securely.
    Returns the Supabase storage path.
    """
    date_str = datetime.now().strftime('%B %d, %Y')
    
    # 1. Ask Gemini to write the official grant
    system_instruction = f"""
    You are the Campus Life Director at SRM University. 
    Write a highly formal 'Official Event Grant & Authorization Certificate'.
    
    Context:
    - Event Title: {title}
    - Organizing Club: {club_name}
    - Department: {dept_name}
    - Approved Budget: {approved_budget} INR
    - Date of Issuance: {date_str}
    
    Structure the document cleanly in Markdown. Include:
    1. A formal header (e.g., 'SRM UNIVERSITY AUTHORIZATION GRANT').
    2. A declaration of official approval.
    3. The exact financial allocation.
    4. A standard compliance and safety clause for student organizations.
    
    CRITICAL: Output ONLY the raw Markdown certificate. Do NOT include any conversational filler, acknowledgements, or introductory sentences like "Here is the certificate." Start immediately with the Markdown header.
    Tone: Authoritative, formal, and administrative. Do not invent any names for the Director.
    """

    response = gemini_client.models.generate_content(
        model='gemini-2.5-pro',
        contents="Please generate the Official Event Grant & Authorization Certificate based on the provided context.",
        config={'system_instruction': system_instruction, 'temperature': 0.2}
    )
    
    # 2. Convert Markdown -> HTML -> PDF
    html_content = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Helvetica, sans-serif; font-size: 14px; line-height: 1.6; color: #111; margin: 40px; }}
            h1 {{ color: #1a365d; text-align: center; border-bottom: 2px solid #1a365d; padding-bottom: 10px; text-transform: uppercase; }}
            h2 {{ color: #2b6cb0; margin-top: 20px; }}
            .seal {{ text-align: center; font-style: italic; margin-top: 50px; color: #666; }}
        </style>
    </head>
    <body>
        {markdown.markdown(response.text)}
        <div class="seal">
            <p>_____________________________________</p>
            <p>Digitally Authorized by the Office of Campus Life<br>Smart Campus Event Management System</p>
            <p>Doc ID: {event_id}</p>
        </div>
    </body>
    </html>
    """

    pdf_buffer = io.BytesIO()
    pisa_status = pisa.CreatePDF(html_content, dest=pdf_buffer)
    
    if pisa_status.err:
        raise Exception("PDF compilation failed during HTML to PDF conversion.")

    # 3. Upload to the secure Supabase directory
    pdf_bytes = pdf_buffer.getvalue()
    storage_path = f"certificates/{event_id}/official_grant.pdf"

    supabase_client.storage.from_("event_files").upload(
        path=storage_path,
        file=pdf_bytes,
        file_options={"content-type": "application/pdf", "upsert": "true"}
    )
    
    # 4. Link it in the database for easy retrieval
    supabase_client.table("event_documents").insert({
        "event_id": event_id,
        "doc_type": "APPROVAL_GRANT", # Notice the new document type
        "storage_path": storage_path
    }).execute()

    return storage_path
