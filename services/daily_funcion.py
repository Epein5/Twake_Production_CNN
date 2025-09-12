from utils.get_topics import get_topics_for_today
from utils.dialog import generate_llm_response
from utils.prompts import template_one_prompt
from utils.video_generator import generate_video
from utils.drive_upload import upload_video_to_drive
from utils.sheets_upload import upload_to_sheets

async def daily_function():
    print("Daily function running")
    topics = get_topics_for_today()
    
    # Google Sheets configuration
    spreadsheet_id = '1m1OQwHvEmTzQr_zR1_GL3YsMQyxZ0OiMiRv7NtuAsiM'
    spreadsheet_id = '1FmMbEU3nxnp06Zeulj9hZUr_1WIqnqNsazOuIU6XKVY'
    
    for item in topics:
        prompt = template_one_prompt.replace("{topic}", item['topic'])
        script = generate_llm_response(prompt)
        print(f"Topic: {item['topic']}, Description: {item['description']}")
        
        if script:
            # Generate the video and upload directly to Drive
            file_id = await generate_video(script)
            print(f"Generated script: {script}")
            
            # Check if video was successfully uploaded
            if file_id:
                # Create the download link
                video_url = f"https://drive.google.com/uc?export=download&id={file_id}"
                print(f"Video uploaded successfully. URL: {video_url}")
                
                # Create a proper title with hashtags
                def generate_title_with_hashtags(topic):
                    # Convert topic to hashtag format
                    topic_hashtag = "#" + topic.replace(" ", "").replace(",", "")
                    
                    # Standard hashtags for your content
                    standard_hashtags = [
                        "#bahunkokhasi",
                        "#viral", 
                        "#nepali",
                        "#comedy",
                        "#tech",
                        "#programming"
                    ]
                    
                    # Combine topic hashtag with standard hashtags
                    all_hashtags = [topic_hashtag] + standard_hashtags
                    title = f"{topic} " + " ".join(all_hashtags)
                    
                    return title
                
                video_title = generate_title_with_hashtags(item['topic'])
                
                # Upload to Google Sheets
                sheet_data = [
                    [video_url, video_title]
                ]
                
                try:
                    upload_to_sheets(sheet_data, spreadsheet_id)
                    print(f"Successfully added to Google Sheets: {item['topic']}")
                except Exception as e:
                    print(f"Error uploading to sheets: {e}")
            else:
                print("Failed to generate or upload video")
        else:
            print("No script generated")