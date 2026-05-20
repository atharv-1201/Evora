from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.core.clients import supabase_client, gemini_client
from app.api.routes import initiation
from app.api.routes import coordinator
from app.api.routes import department
from app.api.routes import admin
from app.api.routes import reimbursement

app = FastAPI(
    title="Smart Campus AI API",
    description="Backend processing engine for the Smart Campus Event Management System",
    version="1.0.0"
)

# Configure CORS for the Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, replace with Next.js domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(initiation.router, prefix="/api/v1/events", tags=["Event Initiation"])
app.include_router(coordinator.router, prefix="/api/v1/coordinator", tags=["Coordinator Actions"])
app.include_router(department.router, prefix="/api/v1/department", tags=["Department & HoD Actions"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["College Administration Actions"])
app.include_router(reimbursement.router, prefix="/api/v1/reimbursement", tags=["Reimbursement Automation"])

@app.get("/health")
async def health_check():
    """Verify API, Database, and LLM connections are operational."""
    try:
        
        db_ping = supabase_client.table("departments").select("id").limit(1).execute()
        
        return {
            "status": "healthy",
            "database_connected": True,
            "gemini_configured": gemini_client is not None,
            "environment": "active"
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service Unhealthy: {str(e)}")
