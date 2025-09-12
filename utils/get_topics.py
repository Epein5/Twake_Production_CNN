from supabase import create_client
from config import settings
from datetime import date

def get_topics_for_today():
    if not settings.SUPABASE_URL or not settings.SUPABASE_ANON_KEY:
        print("Supabase URL or ANON_KEY not set in environment variables.")
        return []
    try:
        supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)
        today = date.today()
        response = supabase.table('ai_ml_topics').select('topic, description').eq('date_to_post', today).execute()
        return response.data
    except Exception as e:
        print(f"Error fetching topics: {e}")
        return []
