from supabase import create_client, Client
from google import genai
from app.core.config import settings

# Initialize Supabase with the SERVICE_ROLE_KEY to bypass RLS for backend operations
if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_KEY:
    raise ValueError("Missing Supabase credentials in environment.")
supabase_client: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY)

# Initialize Google GenAI
if not settings.GEMINI_API_KEY:
    raise ValueError("Missing Gemini API Key in environment.")
gemini_client = genai.Client(api_key=settings.GEMINI_API_KEY)
