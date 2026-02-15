import os
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

# Combined scopes for both Drive and Sheets
SCOPES = [
    'https://www.googleapis.com/auth/drive.file',
    'https://www.googleapis.com/auth/spreadsheets'
]

def _ensure_google_files():
    """Write credentials/token files from env vars if they don't exist (for Docker/Railway)."""
    if not os.path.exists('credentials.json') and os.getenv('GOOGLE_CREDENTIALS_JSON'):
        with open('credentials.json', 'w') as f:
            f.write(os.getenv('GOOGLE_CREDENTIALS_JSON'))

    if not os.path.exists('token.json') and os.getenv('GOOGLE_TOKEN_JSON'):
        with open('token.json', 'w') as f:
            f.write(os.getenv('GOOGLE_TOKEN_JSON'))

def get_authenticated_credentials():
    """
    Get authenticated credentials for both Google Drive and Sheets APIs.

    Returns:
        Credentials: Authenticated Google API credentials.
    """
    _ensure_google_files()

    creds = None
    # The file token.json stores the user's access and refresh tokens
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)

    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    return creds
