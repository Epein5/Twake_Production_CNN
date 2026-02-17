import json
import os
import glob
import asyncio
import subprocess
import tempfile
import imageio_ffmpeg
from elevenlabs.client import ElevenLabs
from moviepy import VideoFileClip, AudioFileClip, concatenate_videoclips, CompositeAudioClip
from pydub import AudioSegment
from config import settings
from utils.drive_upload import upload_video_to_drive

_clips_reencoded = False

def ensure_clips_compatible():
    """Re-encode all video clips to baseline h264 on first run (fixes Docker/Railway compatibility)."""
    global _clips_reencoded
    if _clips_reencoded:
        return

    # Use the same ffmpeg binary that MoviePy uses
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    print(f"Using ffmpeg: {ffmpeg_exe}")

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    clip_dirs = [
        os.path.join(base_dir, "templates", "template_one", "clips"),
        os.path.join(base_dir, "templates"),
    ]

    for clip_dir in clip_dirs:
        for mp4_file in glob.glob(os.path.join(clip_dir, "*.mp4")):
            if "_reenc" in mp4_file:
                continue
            reenc_file = mp4_file.replace(".mp4", "_reenc.mp4")
            try:
                result = subprocess.run(
                    [ffmpeg_exe, "-y", "-i", mp4_file,
                     "-map", "0:v", "-map", "0:a?",
                     "-c:v", "libx264", "-profile:v", "baseline",
                     "-pix_fmt", "yuv420p", "-c:a", "aac",
                     "-movflags", "+faststart", reenc_file],
                    capture_output=True, text=True, timeout=60
                )
                if result.returncode == 0 and os.path.getsize(reenc_file) > 0:
                    # Verify MoviePy can actually read it
                    try:
                        test_clip = VideoFileClip(reenc_file)
                        test_clip.get_frame(0)
                        test_clip.close()
                        os.replace(reenc_file, mp4_file)
                        print(f"Re-encoded and verified: {os.path.basename(mp4_file)}")
                    except Exception as ve:
                        print(f"Re-encoded file failed verification for {os.path.basename(mp4_file)}: {ve}")
                        if os.path.exists(reenc_file):
                            os.remove(reenc_file)
                else:
                    print(f"Re-encode failed for {os.path.basename(mp4_file)}: {result.stderr[-200:]}")
                    if os.path.exists(reenc_file):
                        os.remove(reenc_file)
            except Exception as e:
                print(f"Re-encode error for {os.path.basename(mp4_file)}: {e}")
                if os.path.exists(reenc_file):
                    os.remove(reenc_file)

    _clips_reencoded = True
    print("Clip re-encoding complete.")

async def generate_video(script_json):
    ensure_clips_compatible()
    try:
        script = json.loads(script_json)["script"]
    except (json.JSONDecodeError, KeyError) as e:
        print(f"Error parsing script JSON: {e}")
        print(f"Received script: {script_json[:200]}...")
        return
    
    # Initialize ElevenLabs with timeout configuration
    elevenlabs = ElevenLabs(
        api_key=settings.ELEVENLABS_API_KEY,
        timeout=60  # Increase timeout to 60 seconds
    )
    voice_map = {
        "Sere": settings.JEET_ID,
        "Sarki": settings.SRIKANT_ID,
        "Blue": settings.SHIVANK_ID
    }
    video_map = {
        "Sere": "Hoina_ho_sere.mp4",
        "Sarki": "sarki_solo_talking.mp4", 
        "Blue": "sere_blue_talking.mp4"
    }
    video_clips = []
    temp_audio_dir = "temp_audio"
    os.makedirs(temp_audio_dir, exist_ok=True)

    for i, entry in enumerate(script):
        speaker = entry.get("speaker")
        video_filename = entry.get("video")
        
        if not speaker or not video_filename:
            print(f"Missing speaker or video for entry {i}, skipping.")
            continue
            
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        video_path = os.path.join(base_dir, "templates", "template_one", "clips", video_filename)
        if not os.path.exists(video_path):
            print(f"Video {video_path} not found, skipping.")
            continue

                # Generate audio with fast speech
        voice_id = voice_map.get(speaker)
        if not voice_id:
            # Fallback for "All" or unknown speakers - use Sere's voice
            if speaker == "All":
                voice_id = voice_map.get("Sere")
                print(f"Using Sere's voice for 'All' speaker")
            else:
                print(f"No voice ID for {speaker}, skipping.")
                continue

        try:
            # Retry logic for ElevenLabs API
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    audio = elevenlabs.text_to_speech.convert(
                        text=entry["text"],
                        voice_id=voice_id,
                        model_id="eleven_v3",  # Keep v3 for emotion handling
                        output_format="mp3_22050_32",  # Lower quality for faster processing
                        apply_text_normalization="off"  # Skip normalization for speed
                    )
                    audio_data = b"".join(audio)
                    break  # Success, exit retry loop
                except Exception as retry_error:
                    print(f"Attempt {attempt + 1} failed for {speaker}: {retry_error}")
                    if attempt == max_retries - 1:  # Last attempt
                        raise retry_error
                    await asyncio.sleep(2)  # Wait 2 seconds before retry
        except Exception as e:
            print(f"Error generating audio for {speaker}: {e}")
            print("Skipping audio generation, using video without audio")
            # Use video without original audio
            video_clip = VideoFileClip(video_path).without_audio()
            
            # Upscale video to minimum 720p resolution
            current_height = video_clip.h
            current_width = video_clip.w
            
            # Set minimum resolution (720p = 1280x720)
            min_height = 720
            min_width = 1280
            
            if current_height < min_height or current_width < min_width:
                # Calculate scale factor to maintain aspect ratio
                scale_factor = max(min_height / current_height, min_width / current_width)
                new_width = int(current_width * scale_factor)
                new_height = int(current_height * scale_factor)
                
                # Resize the video
                video_clip = video_clip.resized((new_width, new_height))
                print(f"Upscaled video from {current_width}x{current_height} to {new_width}x{new_height}")
            
            video_clips.append(video_clip)
            continue
        audio_file = f"{temp_audio_dir}/audio_{i}.mp3"
        with open(audio_file, "wb") as f:
            f.write(audio_data)

        # Load video and remove original audio
        video_clip = VideoFileClip(video_path).without_audio()
        
        # Upscale video to minimum 720p resolution
        current_height = video_clip.h
        current_width = video_clip.w
        
        # Set minimum resolution (720p = 1280x720)
        min_height = 720
        min_width = 1280
        
        if current_height < min_height or current_width < min_width:
            # Calculate scale factor to maintain aspect ratio
            scale_factor = max(min_height / current_height, min_width / current_width)
            new_width = int(current_width * scale_factor)
            new_height = int(current_height * scale_factor)
            
            # Resize the video
            video_clip = video_clip.resized((new_width, new_height))
            print(f"Upscaled video from {current_width}x{current_height} to {new_width}x{new_height}")
        
        audio_clip = AudioFileClip(audio_file)
        
        # Handle duration mismatch - extend video if audio is longer
        if audio_clip.duration > video_clip.duration:
            # Repeat the video to match audio duration
            loops_needed = int(audio_clip.duration / video_clip.duration) + 1
            repeated_clips = [video_clip] * loops_needed
            video_clip = concatenate_videoclips(repeated_clips).subclipped(0, audio_clip.duration)
        else:
            # Trim video to match audio duration
            video_clip = video_clip.subclipped(0, audio_clip.duration)

        # Combine video with ElevenLabs audio only
        video_clip = video_clip.with_audio(audio_clip)
        video_clips.append(video_clip)

    # Add ending video with original audio
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ending_video_path = os.path.join(base_dir, "templates", "twake_production.mp4")
    if os.path.exists(ending_video_path):
        ending_clip = VideoFileClip(ending_video_path)  # Keep original audio
        
        # Upscale ending video to minimum 720p resolution
        current_height = ending_clip.h
        current_width = ending_clip.w
        
        # Set minimum resolution (720p = 1280x720)
        min_height = 720
        min_width = 1280
        
        if current_height < min_height or current_width < min_width:
            # Calculate scale factor to maintain aspect ratio
            scale_factor = max(min_height / current_height, min_width / current_width)
            new_width = int(current_width * scale_factor)
            new_height = int(current_height * scale_factor)
            
            # Resize the video
            ending_clip = ending_clip.resized((new_width, new_height))
            print(f"Upscaled ending video from {current_width}x{current_height} to {new_width}x{new_height}")
        
        video_clips.append(ending_clip)
        print("Added ending video with original audio")
    else:
        print("Ending video not found, skipping")

    # Concatenate all video clips
    if not video_clips:
        print("No video clips were generated. Check video files and speaker detection.")
        return
        
    main_video = concatenate_videoclips(video_clips)
    
    # Add background music
    background_music_path = os.path.join(base_dir, "audio", "background_music.mp3")
    if os.path.exists(background_music_path):
        bg_music = AudioFileClip(background_music_path)
        # Repeat background music to match video duration
        if bg_music.duration < main_video.duration:
            loops_needed = int(main_video.duration / bg_music.duration) + 1
            repeated_audio = [bg_music] * loops_needed
            from moviepy import concatenate_audioclips
            bg_music = concatenate_audioclips(repeated_audio).subclipped(0, main_video.duration)
        else:
            bg_music = bg_music.subclipped(0, main_video.duration)
        
        # Reduce background music volume to 10% (lower than before)
        bg_music = bg_music.with_volume_scaled(0.1)
        
        # Combine main audio with background music
        if main_video.audio:
            final_audio = CompositeAudioClip([main_video.audio, bg_music])
            final_video = main_video.with_audio(final_audio)
        else:
            final_video = main_video.with_audio(bg_music)
        
        print("Added background music")
    else:
        final_video = main_video
        print("Background music not found, using video without background music")
    
    # Create temporary file for upload instead of saving locally
    with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as temp_file:
        temp_video_path = temp_file.name
        print(f"Creating temporary video file: {temp_video_path}")
        
    # Write video to temporary file
    final_video.write_videofile(temp_video_path, fps=24)
    
    # Upload to Google Drive
    try:
        print("Uploading video to Google Drive...")
        file_id = upload_video_to_drive(temp_video_path)
        print(f"Video uploaded successfully! File ID: {file_id}")
        
        # Clean up temporary file
        os.unlink(temp_video_path)
        print("Temporary file cleaned up")
        
        # Return the file path (now it's the Google Drive file ID)
        return file_id
        
    except Exception as e:
        print(f"Error uploading to Drive: {e}")
        # Clean up temporary file even on error
        if os.path.exists(temp_video_path):
            os.unlink(temp_video_path)
        return None

    # Cleanup temp files
    for file in os.listdir(temp_audio_dir):
        os.remove(os.path.join(temp_audio_dir, file))
    os.rmdir(temp_audio_dir)
