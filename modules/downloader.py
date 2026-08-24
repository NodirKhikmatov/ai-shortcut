import os
import re
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
import yt_dlp

try:
    from config import TEMP_DIR
except ImportError:
    TEMP_DIR = Path(__file__).parent.parent / "temp"

@dataclass
class DownloadResult:
    """
    Data container for YouTube download results.
    """
    video_path: Path       # Path to raw downloaded MP4 video
    audio_path: Path       # Path to extracted WAV audio file
    title: str            # Cleaned video title
    video_id: str         # YouTube video unique ID
    duration: float       # Total video duration in seconds
    already_existed: bool # True if files already existed in cache and download was skipped

class YouTubeDownloadError(Exception):
    """Custom exception raised when video download or metadata extraction fails."""
    pass

def sanitize_filename(filename: str) -> str:
    """
    Sanitizes a string to make it safe for filesystem filenames.
    Removes special characters, punctuation, and replaces spaces with underscores.
    
    Example: 'CS2: FURIA vs Legacy [Highlights]!' -> 'CS2_FURIA_vs_Legacy_Highlights'
    """
    filename = re.sub(r'[^\w\s-]', '', filename).strip()
    return re.sub(r'[-\s]+', '_', filename)

def validate_youtube_url(url: str) -> bool:
    """
    Validates if the provided string is a valid YouTube URL format.
    """
    if not url or not isinstance(url, str):
        return False
    youtube_regex = r'^(https?://)?(www\.)?(youtube\.com|youtu\.be)/.+$'
    return bool(re.match(youtube_regex, url.strip()))

def get_video_info(url: str) -> dict:
    """
    Extracts YouTube video metadata without downloading video bytes.
    Raises YouTubeDownloadError if URL is invalid or video is unavailable.
    """
    if not validate_youtube_url(url):
        raise YouTubeDownloadError(f"Invalid YouTube URL provided: '{url}'")

    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if not info:
                raise YouTubeDownloadError(f"Unable to extract metadata from URL: '{url}'")
            return info
    except yt_dlp.utils.DownloadError as e:
        raise YouTubeDownloadError(f"Failed to fetch video info: {e}")
    except Exception as e:
        raise YouTubeDownloadError(f"Unexpected error validating URL: {e}")

def download_youtube_video(
    url: str, 
    output_dir: Path = TEMP_DIR,
    force_redownload: bool = False
) -> DownloadResult:
    """
    Downloads YouTube video and extracts speech-optimized WAV audio.
    Prevents re-downloading if video already exists in output_dir.
    
    Args:
        url: Valid YouTube video link
        output_dir: Destination folder path
        force_redownload: If True, forces redownload even if file exists
        
    Returns:
        DownloadResult dataclass instance containing file paths and metadata
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Fetch metadata first to get video ID and sanitized title
    info = get_video_info(url)
    video_id = info.get('id', 'unknown_id')
    raw_title = info.get('title', 'video')
    duration = float(info.get('duration', 0.0))
    
    sanitized_title = sanitize_filename(raw_title)
    
    # Standard output filenames
    video_filename = f"{sanitized_title}_{video_id}_raw.mp4"
    audio_filename = f"{sanitized_title}_{video_id}_audio.wav"
    
    video_path = output_dir / video_filename
    audio_path = output_dir / audio_filename

    # 2. Check if video & audio files ALREADY exist on disk (Skip re-download logic)
    if not force_redownload and video_path.exists() and audio_path.exists():
        if video_path.stat().st_size > 0 and audio_path.stat().st_size > 0:
            print(f"ℹ️ Local video & audio already exist in '{output_dir.name}/'. Skipping download.")
            return DownloadResult(
                video_path=video_path,
                audio_path=audio_path,
                title=raw_title,
                video_id=video_id,
                duration=duration,
                already_existed=True
            )

    # 3. Download highest quality 1080p video stream available (VP9/AV1/H264)
    video_opts = {
        'format': 'bestvideo[height<=1080]+bestaudio/bestvideo+bestaudio/best',
        'merge_output_format': 'mp4',
        'outtmpl': str(video_path),
        'overwrites': True,
        'quiet': False,
        'no_warnings': True,
    }

    print(f"📥 Downloading YouTube Video: '{raw_title}'...")
    try:
        with yt_dlp.YoutubeDL(video_opts) as ydl:
            ydl.download([url])
    except yt_dlp.utils.DownloadError as e:
        raise YouTubeDownloadError(f"Video download failed: {e}")

    # 4. Extract 16kHz mono WAV audio stream for Whisper speech-to-text
    print(f"🎵 Extracting audio stream for local Whisper processing...")
    audio_opts = {
        'format': 'bestaudio/best',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'wav',
            'preferredquality': '192',
        }],
        'outtmpl': str(audio_path.with_suffix('')), # yt-dlp appends .wav automatically
        'overwrites': True,
        'quiet': True,
    }

    try:
        with yt_dlp.YoutubeDL(audio_opts) as ydl:
            ydl.download([url])
    except Exception as e:
        raise YouTubeDownloadError(f"Audio extraction failed: {e}")

    actual_audio_path = audio_path.with_suffix('.wav')
    if not actual_audio_path.exists() and audio_path.exists():
        actual_audio_path = audio_path

    print(f"✅ Download & audio extraction complete: {video_path.name}")

    return DownloadResult(
        video_path=video_path,
        audio_path=actual_audio_path,
        title=raw_title,
        video_id=video_id,
        duration=duration,
        already_existed=False
    )
