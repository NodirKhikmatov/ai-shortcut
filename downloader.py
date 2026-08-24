"""
YouTube Downloader Module Entrypoint
Delegates to modules/downloader.py for reusability.
"""

from modules.downloader import (
    download_youtube_video,
    validate_youtube_url,
    get_video_info,
    sanitize_filename,
    DownloadResult,
    YouTubeDownloadError
)

__all__ = [
    "download_youtube_video",
    "validate_youtube_url",
    "get_video_info",
    "sanitize_filename",
    "DownloadResult",
    "YouTubeDownloadError"
]
