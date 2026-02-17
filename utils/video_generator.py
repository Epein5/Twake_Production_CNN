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


def _process_single_segment(video_path, audio_file, segment_index, temp_dir):
    """Process one video+audio segment: load, sync duration, write to temp file, close everything.
    No upscaling here — done at final concat to save memory."""
    segment_path = os.path.join(temp_dir, f"segment_{segment_index:03d}.mp4")

    video_clip = VideoFileClip(video_path).without_audio()

    if audio_file:
        audio_clip = AudioFileClip(audio_file)
        if audio_clip.duration > video_clip.duration:
            loops = int(audio_clip.duration / video_clip.duration) + 1
            video_clip = concatenate_videoclips([video_clip] * loops).subclipped(0, audio_clip.duration)
        else:
            video_clip = video_clip.subclipped(0, audio_clip.duration)
        video_clip = video_clip.with_audio(audio_clip)

    video_clip.write_videofile(segment_path, fps=24, logger=None)
    video_clip.close()
    print(f"Segment {segment_index} written: {os.path.basename(video_path)}")
    return segment_path


def _process_ending_segment(video_path, segment_index, temp_dir):
    """Process ending video (keeps original audio). No upscaling here."""
    segment_path = os.path.join(temp_dir, f"segment_{segment_index:03d}.mp4")

    video_clip = VideoFileClip(video_path)
    video_clip.write_videofile(segment_path, fps=24, logger=None)
    video_clip.close()
    print(f"Ending segment written")
    return segment_path


def _concatenate_with_ffmpeg(segment_files, output_path, bg_music_path=None):
    """Concatenate segment files using ffmpeg concat demuxer (no MoviePy, no memory issues)."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    # Write concat list file
    concat_list = os.path.join(os.path.dirname(segment_files[0]), "concat_list.txt")
    with open(concat_list, "w") as f:
        for seg in segment_files:
            f.write(f"file '{seg}'\n")

    # Upscale filter to 720p minimum
    scale_filter = "scale=1280:720:force_original_aspect_ratio=increase,pad=1280:720:(ow-iw)/2:(oh-ih)/2"

    if bg_music_path and os.path.exists(bg_music_path):
        # Concat + upscale + mix background music in ONE ffmpeg command
        result = subprocess.run(
            [ffmpeg_exe, "-y",
             "-f", "concat", "-safe", "0", "-i", concat_list,
             "-stream_loop", "-1", "-i", bg_music_path,
             "-filter_complex",
             f"[0:v]{scale_filter}[v];[1:a]volume=0.1[bg];[0:a][bg]amix=inputs=2:duration=first[a]",
             "-map", "[v]", "-map", "[a]",
             "-c:v", "libx264", "-preset", "fast",
             "-c:a", "aac", "-shortest",
             output_path],
            capture_output=True, text=True, timeout=600
        )
        if result.returncode != 0 or not os.path.exists(output_path) or os.path.getsize(output_path) < 1000:
            print(f"Background music mix failed (rc={result.returncode}): {result.stderr[-500:]}")
            print("Falling back to concat without background music...")
            if os.path.exists(output_path):
                os.remove(output_path)
            result2 = subprocess.run(
                [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
                 "-vf", scale_filter, "-c:v", "libx264", "-preset", "fast",
                 "-c:a", "aac", output_path],
                capture_output=True, text=True, timeout=600
            )
            if result2.returncode != 0:
                print(f"Fallback concat also failed (rc={result2.returncode}): {result2.stderr[-500:]}")
    else:
        result = subprocess.run(
            [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
             "-vf", scale_filter, "-c:v", "libx264", "-preset", "fast",
             "-c:a", "aac", output_path],
            capture_output=True, text=True, timeout=600
        )
        if result.returncode != 0:
            print(f"Concat failed (rc={result.returncode}): {result.stderr[-500:]}")

    os.remove(concat_list)
    exists = os.path.exists(output_path) and os.path.getsize(output_path) > 1000
    if exists:
        size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"Output video: {size_mb:.1f} MB")
    else:
        print(f"ERROR: Output video is missing or empty!")
    return exists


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
        timeout=60
    )
    voice_map = {
        "Sere": settings.JEET_ID,
        "Sarki": settings.SRIKANT_ID,
        "Blue": settings.SHIVANK_ID
    }

    segment_files = []
    temp_audio_dir = "temp_audio"
    temp_segment_dir = tempfile.mkdtemp(prefix="twake_segments_")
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

        voice_id = voice_map.get(speaker)
        if not voice_id:
            if speaker == "All":
                voice_id = voice_map.get("Sere")
                print(f"Using Sere's voice for 'All' speaker")
            else:
                print(f"No voice ID for {speaker}, skipping.")
                continue

        # Generate audio
        audio_file = None
        try:
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    audio = elevenlabs.text_to_speech.convert(
                        text=entry["text"],
                        voice_id=voice_id,
                        model_id="eleven_v3",
                        output_format="mp3_22050_32",
                        apply_text_normalization="off"
                    )
                    audio_data = b"".join(audio)
                    audio_file = f"{temp_audio_dir}/audio_{i}.mp3"
                    with open(audio_file, "wb") as f:
                        f.write(audio_data)
                    break
                except Exception as retry_error:
                    print(f"Attempt {attempt + 1} failed for {speaker}: {retry_error}")
                    if attempt == max_retries - 1:
                        raise retry_error
                    await asyncio.sleep(2)
        except Exception as e:
            print(f"Error generating audio for {speaker}: {e}")
            print("Using video without TTS audio")

        # Process segment: open clip, combine with audio, write to temp file, close everything
        try:
            seg_path = _process_single_segment(video_path, audio_file, i, temp_segment_dir)
            segment_files.append(seg_path)
        except Exception as e:
            print(f"Error processing segment {i} ({video_filename}): {e}")
            continue

    # Add ending video
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ending_video_path = os.path.join(base_dir, "templates", "twake_production.mp4")
    if os.path.exists(ending_video_path):
        try:
            seg_path = _process_ending_segment(ending_video_path, len(script), temp_segment_dir)
            segment_files.append(seg_path)
            print("Added ending video with original audio")
        except Exception as e:
            print(f"Error processing ending video: {e}")
    else:
        print("Ending video not found, skipping")

    if not segment_files:
        print("No segments were generated.")
        return

    # Concatenate all segments using ffmpeg (no MoviePy needed, no memory issues)
    with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as temp_file:
        temp_video_path = temp_file.name

    background_music_path = os.path.join(base_dir, "audio", "background_music.mp3")
    print(f"Concatenating {len(segment_files)} segments...")
    success = _concatenate_with_ffmpeg(segment_files, temp_video_path, background_music_path)

    if not success:
        print("Failed to concatenate video segments. Check ffmpeg errors above.")
        return None

    # Cleanup segment temp files
    for seg in segment_files:
        if os.path.exists(seg):
            os.remove(seg)
    if os.path.exists(temp_segment_dir):
        os.rmdir(temp_segment_dir)

    # Upload to Google Drive
    try:
        print("Uploading video to Google Drive...")
        file_id = upload_video_to_drive(temp_video_path)
        print(f"Video uploaded successfully! File ID: {file_id}")
        os.unlink(temp_video_path)
        print("Temporary file cleaned up")
        return file_id
    except Exception as e:
        print(f"Error uploading to Drive: {e}")
        if os.path.exists(temp_video_path):
            os.unlink(temp_video_path)
        return None
    finally:
        # Cleanup temp audio files
        for file in os.listdir(temp_audio_dir):
            os.remove(os.path.join(temp_audio_dir, file))
        if os.path.exists(temp_audio_dir):
            os.rmdir(temp_audio_dir)
