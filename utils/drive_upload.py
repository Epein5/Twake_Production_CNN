import os
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from utils.auth import get_authenticated_credentials

def upload_video_to_drive(file_path, folder_id='1Ac17YHWif1re6zY88LtPJB48gU6pn5Tz'):
    """
    Uploads a video file to Google Drive.

    Args:
        file_path (str): Path to the video file to upload.
        folder_id (str, optional): ID of the folder to upload to. If None, uploads to root.

    Returns:
        str: The ID of the uploaded file.
    """
    creds = get_authenticated_credentials()
    service = build('drive', 'v3', credentials=creds)

    file_metadata = {'name': os.path.basename(file_path)}
    if folder_id:
        file_metadata['parents'] = [folder_id]

    media = MediaFileUpload(file_path, mimetype='video/mp4')

    file = service.files().create(body=file_metadata,
                                  media_body=media,
                                  fields='id').execute()

    print(f'File ID: {file.get("id")}')
    return file.get('id')
    return file.get('id')

