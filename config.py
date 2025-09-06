
import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
	OPENAI_AZURE_API_KEY = os.getenv('AZURE_API_KEY')
	OPENAI_AZURE_ENDPOINT = os.getenv('AZURE_ENDPOINT')
	OPENAI_AZURE_API_VERSION = os.getenv('AZURE_API_VERSION')
	OPENAI_AZURE_DEPLOYMENT = os.getenv('AZURE_DEPLOYMENT')

settings = Settings()
