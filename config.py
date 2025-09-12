
import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
	AZURE_API_KEY = os.getenv('AZURE_API_KEY')
	AZURE_ENDPOINT = os.getenv('AZURE_ENDPOINT')
	AZURE_API_VERSION = os.getenv('AZURE_API_VERSION')
	AZURE_DEPLOYMENT = os.getenv('AZURE_DEPLOYMENT')
	SUPABASE_URL = os.getenv('SUPABASE_URL')
	SUPABASE_ANON_KEY = os.getenv('SUPABASE_ANON_KEY')
	SUPABASE_SERVICE_ROLE_KEY = os.getenv('SUPABASE_SERVICE_ROLE_KEY')
	ELEVENLABS_API_KEY = os.getenv('ELEVENLABS_API_KEY')
	SHIVANK_ID = os.getenv('SHIVANK_ID')  # For Sere
	SRIKANT_ID = os.getenv('SRIKANT_ID')  # For Sarki
	JEET_ID = os.getenv('JEET_ID')  # For Blue

settings = Settings()
