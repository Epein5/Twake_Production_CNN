import os
from googleapiclient.discovery import build
from utils.auth import get_authenticated_credentials

def upload_to_sheets(data, spreadsheet_id, range_name='Sheet1!A1'):
    """
    Uploads data to Google Sheets.

    Args:
        data (list of lists): The data to upload, e.g., [['Name', 'Age'], ['John', 25]]
        spreadsheet_id (str): The ID of the Google Sheet.
        range_name (str): The range to update, e.g., 'Sheet1!A1'

    Returns:
        dict: The response from the API.
    """
    creds = get_authenticated_credentials()
    service = build('sheets', 'v4', credentials=creds)

    body = {
        'values': data
    }

    result = service.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id,
        range=range_name,
        valueInputOption='RAW',
        body=body
    ).execute()

    print(f'Updated {result.get("updates").get("updatedRange")}')
    return result

# Example usage:
# data = [['Name', 'Age'], ['Alice', 30], ['Bob', 25]]
# spreadsheet_id = 'your_spreadsheet_id_here'
# upload_to_sheets(data, spreadsheet_id)
